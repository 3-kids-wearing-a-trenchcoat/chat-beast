"""The vote mode: the value with the most live votes wins."""

from collections.abc import Mapping
from typing import Literal

from pydantic import Field

from chat_beast.core.modes.base import DecisionMode, HeldValue, Tally
from chat_beast.core.requests import LiveRequests, Priority, Request
from chat_beast.core.settings import Settings


class VoteSettings(Settings):
    type: Literal["vote"]
    margin_percent: float = Field(default=10, ge=0, allow_inf_nan=False)
    """How far a challenger must lead the current value to replace it."""
    minimum_seconds: float = Field(default=3, ge=0)

    def create(self) -> DecisionMode:
        return VoteMode(self)


class VoteMode:
    """The value with the most live votes wins. Each chatter has one vote per priority level."""

    def __init__(self, settings: VoteSettings) -> None:
        self._margin_percent = settings.margin_percent
        self._requests = LiveRequests()
        self._held = HeldValue(settings.minimum_seconds)

    def request(self, request: Request, now: float) -> None:
        self._requests.replace(request, now)
        self.tick(now)

    def tick(self, now: float) -> None:
        self._requests.drop_expired(now)
        requests = self._requests.highest_level()
        if requests:
            priority = requests[0].priority
            self._held.update(self._winner(requests, priority), priority, now)
        else:
            self._held.update(None, Priority.LOW, now)

    def value(self) -> str | None:
        return self._held.value

    def change_values(self, new_names: Mapping[str, str]) -> None:
        self._requests.change_values(new_names)
        self._held.change_values(new_names)

    def change_settings(self, settings: Settings) -> None:
        assert isinstance(settings, VoteSettings)
        self._margin_percent = settings.margin_percent
        self._held.minimum_seconds = settings.minimum_seconds

    def display(self) -> Tally:
        requests = self._requests.highest_level()
        return Tally(_count(requests), sum(request.brings_up_meter for request in requests))

    def _winner(self, requests: list[Request], priority: Priority) -> str:
        votes = _count(requests)
        most = max(votes.values())
        leader = next(
            request.value for request in reversed(requests) if votes[request.value] == most
        )
        # A value chosen on another level has no advantage on this one.
        current = self._held.value if self._held.priority == priority else None
        if current in votes:
            tied = votes[current] == most
            if tied or most * 100 < votes[current] * (100 + self._margin_percent):
                return current
        return leader


def _count(requests: list[Request]) -> dict[str, int]:
    votes: dict[str, int] = {}
    for request in requests:
        votes[request.value] = votes.get(request.value, 0) + 1
    return votes
