"""The runner: passes events and the time to the beast, and its changes to whoever needs them."""

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import datetime

from chat_beast.core.beast import Beast, TraitChange
from chat_beast.core.editing import Edit
from chat_beast.core.events import StandardEvent
from chat_beast.core.history import History
from chat_beast.core.meter import MeterView
from chat_beast.core.placement import Placement

TICK_SECONDS = 0.1
MAX_WAITING_EVENTS = 1000
MAX_WAITING_CHANGES = 100

logger = logging.getLogger(__name__)

type Output = Callable[[TraitChange], Awaitable[None]]
"""Something that's told about every change, such as a bot's adapter."""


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

    Both are handled one at a time, in order. Outputs get changes separately, each at its own pace.
    """

    def __init__(self, beast: Beast, outputs: Sequence[Output] = ()) -> None:
        self.picture = Picture(_scene(beast))
        self.history = History()
        self._beast = beast
        self._events: asyncio.Queue[tuple[StandardEvent, bool]] = asyncio.Queue(MAX_WAITING_EVENTS)
        self._outputs = [
            (output, asyncio.Queue[TraitChange](MAX_WAITING_CHANGES)) for output in outputs
        ]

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
        self._announce(self._beast.reset())

    def apply(self, edit: Edit) -> None:
        """Change the beast's settings at once, keeping what chat asked for."""
        now = time.monotonic()
        self._announce(self._beast.change(edit.settings, edit.renamed, edit.moved, now))

    async def run(self) -> None:
        """Run until cancelled."""
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(self._drive())
            for output, changes in self._outputs:
                tasks.create_task(_deliver(output, changes))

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
        self._announce(self._beast.handle(event, now) if event else self._beast.tick(now))

    def _announce(self, changes: list[TraitChange]) -> None:
        self.picture.show(_scene(self._beast))
        for change in changes:
            for _, waiting in self._outputs:
                try:
                    waiting.put_nowait(change)
                except asyncio.QueueFull:
                    logger.warning("An output is too slow, so it misses %r", change)


def _scene(beast: Beast) -> Scene:
    return Scene(beast.images(), beast.placement, beast.meters())


async def _deliver(output: Output, changes: asyncio.Queue[TraitChange]) -> None:
    while True:
        change = await changes.get()
        try:
            await output(change)
        except Exception:
            logger.exception("An output couldn't handle %r", change)
