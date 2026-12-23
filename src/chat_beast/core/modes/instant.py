"""The instant mode: the newest live request wins."""

from collections.abc import Mapping
from typing import Literal

from pydantic import Field

from chat_beast.core.modes.base import DecisionMode, HeldValue
from chat_beast.core.requests import LiveRequests, Priority, Request
from chat_beast.core.settings import Settings


class InstantSettings(Settings):
    type: Literal["instant"]
    minimum_seconds: float = Field(default=3, ge=0)

    def create(self) -> DecisionMode:
        return InstantMode(self)


class InstantMode:
    """The newest live request wins. When it expires, the previous one resumes if still live."""

    def __init__(self, settings: InstantSettings) -> None:
        self._requests = LiveRequests()
        self._held = HeldValue(settings.minimum_seconds)

    def request(self, request: Request, now: float) -> None:
        self._requests.add(request, now)
        self.tick(now)

    def tick(self, now: float) -> None:
        self._requests.drop_expired(now)
        requests = self._requests.highest_level()
        if requests:
            self._held.update(requests[-1].value, requests[-1].priority, now)
        else:
            self._held.update(None, Priority.LOW, now)

    def value(self) -> str | None:
        return self._held.value

    def change_values(self, new_names: Mapping[str, str]) -> None:
        self._requests.change_values(new_names)
        self._held.change_values(new_names)

    def change_settings(self, settings: Settings) -> None:
        assert isinstance(settings, InstantSettings)
        self._held.minimum_seconds = settings.minimum_seconds

    def display(self) -> None:
        return None
