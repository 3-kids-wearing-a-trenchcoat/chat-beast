"""The turns mode: requests are shown one after another."""

import dataclasses
from collections import deque
from collections.abc import Mapping, Sequence
from typing import Literal

from chat_beast.core.modes.base import DecisionMode
from chat_beast.core.requests import Request
from chat_beast.core.settings import Settings


class TurnsSettings(Settings):
    type: Literal["turns"]

    def create(self) -> DecisionMode:
        return TurnsMode()


class TurnsMode:
    """Each request is shown for its whole lifetime, which starts when the ones before it are done.
    There's no limit to how many wait."""

    def __init__(self) -> None:
        self._waiting: deque[Request] = deque()
        self._current: Request | None = None
        self._ends = 0.0

    def request(self, requests: Sequence[Request], now: float) -> None:
        self.tick(now)
        self._waiting.extend(requests)
        self.tick(now)

    def tick(self, now: float) -> None:
        while self._current is None or self._ends <= now:
            # The next turn starts when this one ended, even if the tick is late.
            start = now if self._current is None else self._ends
            if not self._waiting:
                self._current = None
                return
            self._current = self._waiting.popleft()
            self._ends = start + self._current.lifetime

    def value(self) -> str | None:
        return self._current.value if self._current else None

    def change_values(self, new_names: Mapping[str, str]) -> None:
        self._waiting = deque(
            dataclasses.replace(request, value=new_names[request.value])
            for request in self._waiting
            if request.value in new_names
        )
        if self._current:
            new_name = new_names.get(self._current.value)
            self._current = (
                None if new_name is None else dataclasses.replace(self._current, value=new_name)
            )

    def change_settings(self, settings: Settings) -> None:
        assert isinstance(settings, TurnsSettings)

    def display(self) -> None:
        return None
