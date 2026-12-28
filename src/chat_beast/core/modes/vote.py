"""The vote mode: the value with the most live votes wins."""

from collections.abc import Sequence
from typing import Literal

from pydantic import Field

from chat_beast.core.modes.base import DecisionMode, HoldingMode, HoldingSettings, Tally
from chat_beast.core.requests import Request
from chat_beast.core.settings import Settings


class MeterSettings(Settings):
    """When the vote meter shows this vote."""

    show: Literal["never", "votes", "always"] = "votes"
    minimum_votes: int = Field(default=1, ge=1)
    """How many votes it takes to bring up the meter, if it shows when there are votes."""


class VoteSettings(HoldingSettings):
    type: Literal["vote"]
    minimum_seconds: float = Field(default=3, ge=0, allow_inf_nan=False)
    margin_percent: float = Field(default=10, ge=0, allow_inf_nan=False)
    """How far a challenger must lead the current value to replace it."""
    meter: MeterSettings = MeterSettings()

    def create(self) -> DecisionMode:
        return VoteMode(self)


class VoteMode(HoldingMode):
    """The value with the most live votes wins. Each chatter has one vote."""

    def __init__(self, settings: VoteSettings) -> None:
        super().__init__(settings)
        self._margin_percent = settings.margin_percent

    def change_settings(self, settings: Settings) -> None:
        super().change_settings(settings)
        assert isinstance(settings, VoteSettings)
        self._margin_percent = settings.margin_percent

    def display(self) -> Tally:
        requests = self._requests.oldest_first()
        return Tally(_count(requests), sum(request.brings_up_meter for request in requests))

    def request(self, requests: Sequence[Request], now: float) -> None:
        super().request(requests[:1], now)  # One event is one vote, whoever sent it.

    def _add(self, request: Request, now: float) -> None:
        self._requests.replace(request, now)

    def _choose(self, requests: list[Request]) -> str:
        votes = _count(requests)
        most = max(votes.values())
        current = self._value
        if current in votes:
            tied = votes[current] == most
            if tied or most * 100 < votes[current] * (100 + self._margin_percent):
                return current
        return next(request.value for request in reversed(requests) if votes[request.value] == most)


def _count(requests: list[Request]) -> dict[str, int]:
    votes: dict[str, int] = {}
    for request in requests:
        votes[request.value] = votes.get(request.value, 0) + 1
    return votes
