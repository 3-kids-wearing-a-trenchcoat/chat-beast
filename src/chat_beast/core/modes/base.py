"""What decision modes have in common."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from pydantic import Field

from chat_beast.core.requests import LiveRequests, Request
from chat_beast.core.settings import Settings


@dataclass(frozen=True)
class Tally:
    """How a vote stands, for the vote meter."""

    votes: Mapping[str, int]
    """The live votes, for each value that has any."""
    for_meter: int
    """How many of them bring up the meter."""


class DecisionMode(Protocol):
    """Turns the requests of one group of triggers into its value. Keeps its own state.

    Modes use the time they're given and never count ticks, so a late tick changes nothing.
    """

    def request(self, requests: Sequence[Request], now: float) -> None:
        """An event fired triggers in the group. Their requests are in the order of the list, and
        the first one beats the others (ADR 0054)."""

    def tick(self, now: float) -> None:
        """Time passed."""

    def value(self) -> str | None:
        """The chosen value, or None if nothing is active."""

    def change_values(self, new_names: Mapping[str, str]) -> None:
        """The trait's values were edited. Drop whatever belongs to a value without a new name."""

    def change_settings(self, settings: Settings) -> None:
        """The streamer changed the settings of this same mode. Keep the requests."""

    def display(self) -> Tally | None:
        """Data for the mode's own overlay, or None if it has none."""


class HoldingSettings(Settings):
    """Settings of a mode that keeps each value for a minimum time."""

    minimum_seconds: float = Field(default=0, ge=0, allow_inf_nan=False)


class HoldingMode:
    """A mode that chooses one of the live requests, and keeps its value for a minimum time, so that
    the beast doesn't switch too rapidly."""

    def __init__(self, settings: HoldingSettings) -> None:
        self._requests = LiveRequests()
        self._value: str | None = None
        self._since = 0.0
        self._minimum_seconds = settings.minimum_seconds

    def request(self, requests: Sequence[Request], now: float) -> None:
        for request in reversed(requests):  # So that the first one is the newest.
            self._add(request, now)
        self.tick(now)

    def tick(self, now: float) -> None:
        self._requests.drop_expired(now)
        requests = self._requests.oldest_first()
        wanted = self._choose(requests) if requests else None
        if wanted != self._value and (
            self._value is None or now - self._since >= self._minimum_seconds
        ):
            self._value = wanted
            self._since = now

    def value(self) -> str | None:
        return self._value

    def change_values(self, new_names: Mapping[str, str]) -> None:
        self._requests.change_values(new_names)
        if self._value is not None:
            self._value = new_names.get(self._value)

    def change_settings(self, settings: Settings) -> None:
        assert isinstance(settings, HoldingSettings)
        self._minimum_seconds = settings.minimum_seconds

    def display(self) -> Tally | None:
        return None

    def _add(self, request: Request, now: float) -> None:
        self._requests.add(request, now)

    def _choose(self, requests: list[Request]) -> str:
        """The value to show of these requests, oldest first."""
        return requests[-1].value
