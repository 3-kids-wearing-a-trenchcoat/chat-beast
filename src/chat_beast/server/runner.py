"""The runner: passes events and the time to the beast, and its changes to whoever needs them."""

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence

from chat_beast.core.beast import Beast, TraitChange
from chat_beast.core.events import StandardEvent

TICK_SECONDS = 0.1
MAX_WAITING_EVENTS = 1000
MAX_WAITING_CHANGES = 100

logger = logging.getLogger(__name__)

type Output = Callable[[TraitChange], Awaitable[None]]
"""Something that's told about every change, such as a bot's adapter."""


class Picture:
    """The images to show now. Whoever follows it gets the latest, however slow they are."""

    def __init__(self, images: list[str]) -> None:
        self._images = images
        self._changed = asyncio.Event()

    def show(self, images: list[str]) -> None:
        if images != self._images:
            self._images = images
            self._changed.set()
            self._changed = asyncio.Event()

    async def follow(self) -> AsyncIterator[list[str]]:
        """The current images, and then the new ones whenever they change."""
        while True:
            changed = self._changed
            yield self._images
            await changed.wait()


class Runner:
    """Drives the beast (ADR 0009): events as they arrive, and a fixed tick so requests expire.

    Both are handled one at a time, in order. Outputs get changes separately, each at its own pace.
    """

    def __init__(self, beast: Beast, outputs: Sequence[Output] = ()) -> None:
        self.picture = Picture(beast.images())
        self._beast = beast
        self._events: asyncio.Queue[StandardEvent] = asyncio.Queue(MAX_WAITING_EVENTS)
        self._outputs = [
            (output, asyncio.Queue[TraitChange](MAX_WAITING_CHANGES)) for output in outputs
        ]

    def submit(self, event: StandardEvent) -> bool:
        """Queue an event for the beast. False if too many are already waiting."""
        try:
            self._events.put_nowait(event)
        except asyncio.QueueFull:
            return False
        return True

    async def run(self) -> None:
        """Run until cancelled."""
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(self._drive())
            for output, changes in self._outputs:
                tasks.create_task(_deliver(output, changes))

    async def _drive(self) -> None:
        while True:
            try:
                # The beast also notices expired requests when it handles an event, so a busy chat
                # can't delay them.
                async with asyncio.timeout(TICK_SECONDS):
                    event = await self._events.get()
            except TimeoutError:
                event = None
            try:
                self._update(event)
            except Exception:
                logger.exception("The beast couldn't handle %r", event)

    def _update(self, event: StandardEvent | None) -> None:
        now = time.monotonic()
        changes = self._beast.handle(event, now) if event else self._beast.tick(now)
        self.picture.show(self._beast.images())
        for change in changes:
            for _, waiting in self._outputs:
                try:
                    waiting.put_nowait(change)
                except asyncio.QueueFull:
                    logger.warning("An output is too slow, so it misses %r", change)


async def _deliver(output: Output, changes: asyncio.Queue[TraitChange]) -> None:
    while True:
        change = await changes.get()
        try:
            await output(change)
        except Exception:
            logger.exception("An output couldn't handle %r", change)
