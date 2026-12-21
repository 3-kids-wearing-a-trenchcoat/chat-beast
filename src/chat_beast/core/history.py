"""The recently received events, and what each one did."""

from collections import deque
from dataclasses import dataclass
from datetime import datetime

from chat_beast.core.beast import Fired
from chat_beast.core.events import StandardEvent


@dataclass(frozen=True)
class AcceptedEvent:
    number: int
    time: datetime
    event: StandardEvent
    simulated: bool
    fired: tuple[Fired, ...]


@dataclass(frozen=True)
class RejectedEvent:
    number: int
    time: datetime
    received: str
    """What arrived, as text."""
    reason: str


type ReceivedEvent = AcceptedEvent | RejectedEvent


class History:
    """Keeps the newest events. Chat messages that fire no trigger are kept apart, so that a busy
    chat doesn't push out everything else."""

    def __init__(self, size: int = 50) -> None:
        self._size = size
        self._events: deque[ReceivedEvent] = deque(maxlen=size)
        self._idle_chat: deque[ReceivedEvent] = deque(maxlen=size)
        self.count = 0
        """How many events have been added in total."""

    def accept(
        self, event: StandardEvent, fired: tuple[Fired, ...], simulated: bool, time: datetime
    ) -> None:
        self.count += 1
        idle_chat = event.kind == "chat" and not fired
        events = self._idle_chat if idle_chat else self._events
        events.append(AcceptedEvent(self.count, time, event, simulated, fired))

    def reject(self, received: str, reason: str, time: datetime) -> None:
        self.count += 1
        self._events.append(RejectedEvent(self.count, time, received, reason))

    def newest(self, idle_chat: bool) -> list[ReceivedEvent]:
        """The events, newest first, with or without chat messages that fired no trigger."""
        events = [*self._events, *(self._idle_chat if idle_chat else ())]
        return sorted(events, key=lambda event: event.number, reverse=True)[: self._size]
