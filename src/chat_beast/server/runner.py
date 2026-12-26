"""The runner: passes events and the time to the beast, and its changes to whoever needs them."""

import asyncio
import logging
import math
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import datetime

from chat_beast.core.beast import Beast
from chat_beast.core.editing import Edit
from chat_beast.core.events import StandardEvent
from chat_beast.core.history import History
from chat_beast.core.meter import MeterView
from chat_beast.core.placement import Placement
from chat_beast.core.rules import RuleRun
from chat_beast.core.traits import TraitChange

TICK_SECONDS = 0.1
MAX_WAITING_EVENTS = 1000
MAX_WAITING_OUTPUTS = 100
MAX_COMMAND_DELAY_SECONDS = 5
"""Commands are reactions to a moment, so a later one is skipped (ADR 0043)."""

logger = logging.getLogger(__name__)

type Output[T] = Callable[[T], Awaitable[None]]
"""Something that's told about every change, or that runs the rules' commands."""


@dataclass(frozen=True)
class Scene:
    """What the overlay shows."""

    images: list[str]
    """From the bottom layer to the top."""
    placement: Placement
    meters: list[MeterView]


class Picture:
    """The scene to show now. Whoever follows it gets the latest, however slow they are."""

    def __init__(self, scene: Scene) -> None:
        self._scene = scene
        self._changed = asyncio.Event()

    def show(self, scene: Scene) -> None:
        if scene != self._scene:
            self._scene = scene
            self._changed.set()
            self._changed = asyncio.Event()

    async def follow(self) -> AsyncIterator[Scene]:
        """The current scene, and then the new ones whenever it changes."""
        while True:
            changed = self._changed
            yield self._scene
            await changed.wait()


class Runner:
    """Drives the beast (ADR 0009): events as they arrive, and a fixed tick so requests expire.

    Both are handled one at a time, in order. Outputs get changes separately, each at its own pace,
    and so does `run_command`, which runs the commands of the streamer's rules.
    """

    def __init__(
        self,
        beast: Beast,
        outputs: Sequence[Output[TraitChange]] = (),
        run_command: Output[RuleRun] | None = None,
    ) -> None:
        self.picture = Picture(_scene(beast))
        self.history = History()
        self._beast = beast
        self._events: asyncio.Queue[tuple[StandardEvent, bool]] = asyncio.Queue(MAX_WAITING_EVENTS)
        self._outputs = [_Outlet(output) for output in outputs]
        self._commands = (
            _Outlet(run_command, MAX_COMMAND_DELAY_SECONDS) if run_command is not None else None
        )

    @property
    def values(self) -> dict[str, str]:
        """Each trait's current value."""
        return self._beast.values

    @property
    def image_names(self) -> set[str]:
        """Every image the beast can show."""
        return self._beast.image_names

    def submit(self, event: StandardEvent, simulated: bool = False) -> bool:
        """Queue an event for the beast. False if too many are already waiting."""
        try:
            self._events.put_nowait((event, simulated))
        except asyncio.QueueFull:
            return False
        return True

    def back_to_default(self) -> None:
        """Drop all of the beast's requests and overrides at once, ahead of any waiting events."""
        self._announce(self._beast.reset(), time.monotonic())

    def apply(self, edit: Edit) -> None:
        """Change the beast's settings at once, keeping what chat asked for."""
        now = time.monotonic()
        self._announce(self._beast.change(edit.settings, edit.renamed, edit.moved, now), now)

    async def run(self) -> None:
        """Run until cancelled."""
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(self._drive())
            for outlet in self._outputs:
                tasks.create_task(outlet.deliver())
            if self._commands:
                tasks.create_task(self._commands.deliver())

    async def _drive(self) -> None:
        while True:
            event, simulated = None, False
            try:
                # The beast also notices expired requests when it handles an event, so a busy chat
                # can't delay them.
                async with asyncio.timeout(TICK_SECONDS):
                    event, simulated = await self._events.get()
            except TimeoutError:
                pass
            try:
                self._update(event, simulated)
            except Exception:
                logger.exception("The beast couldn't handle %r", event)

    def _update(self, event: StandardEvent | None, simulated: bool) -> None:
        now = time.monotonic()
        if event:
            self.history.accept(event, self._beast.fired(event), simulated, datetime.now())
        self._announce(self._beast.handle(event, now) if event else self._beast.tick(now), now)

    def _announce(self, changes: list[TraitChange], now: float) -> None:
        self.picture.show(_scene(self._beast))
        for change in changes:
            for outlet in self._outputs:
                outlet.put(change)
        for run in self._beast.rule_runs(changes, now):
            if self._commands:
                self._commands.put(run)


def _scene(beast: Beast) -> Scene:
    return Scene(beast.images(), beast.placement, beast.meters())


class _Outlet[T]:
    """Passes things on to an output, one at a time and in order, without holding up the beast."""

    def __init__(self, output: Output[T], max_delay: float = math.inf) -> None:
        self._output = output
        self._max_delay = max_delay
        """After waiting longer than this, in seconds, something isn't passed on anymore."""
        self._waiting = asyncio.Queue[tuple[T, float]](MAX_WAITING_OUTPUTS)

    def put(self, item: T) -> None:
        try:
            self._waiting.put_nowait((item, time.monotonic()))
        except asyncio.QueueFull:
            logger.warning("An output is too slow, so it misses %r", item)

    async def deliver(self) -> None:
        while True:
            item, since = await self._waiting.get()
            if time.monotonic() - since > self._max_delay:
                logger.warning("It's too late for %r, so it's skipped", item)
                continue
            try:
                await self._output(item)
            except Exception:
                logger.exception("An output couldn't handle %r", item)
