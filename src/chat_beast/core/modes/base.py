"""What decision modes have in common."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from chat_beast.core.requests import Priority, Request
from chat_beast.core.settings import Settings


@dataclass(frozen=True)
class Tally:
    """How a vote stands, for the vote meter."""

    votes: Mapping[str, int]
    """The votes that count now, for each value that has any."""
    for_meter: int
    """How many of them bring up the meter."""


class DecisionMode(Protocol):
    """Turns the requests for one trait into its value. Keeps its own state.

    Modes use the time they're given and never count ticks, so a late tick changes nothing.
    """

    def request(self, request: Request, now: float) -> None:
        """A trigger sent a request."""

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


class HeldValue:
    """Keeps a mode's value for a minimum time, so that the beast doesn't switch too rapidly.

    The minimum time doesn't apply when there's no value, or against a higher priority level.
    """

    def __init__(self, minimum_seconds: float) -> None:
        self.minimum_seconds = minimum_seconds
        self.priority = Priority.LOW
        self._since = 0.0
        self.value: str | None = None

    def change_values(self, new_names: Mapping[str, str]) -> None:
        if self.value is not None:
            self.value = new_names.get(self.value)

    def update(self, value: str | None, priority: Priority, now: float) -> None:
        """Switch to the value the mode wants now, unless the current one must stay longer."""
        if value is not None and value == self.value:
            self.priority = priority
            return
        may_switch = (
            self.value is None
            or now - self._since >= self.minimum_seconds
            or (value is not None and priority > self.priority)
        )
        if may_switch:
            self.value = value
            self.priority = priority
            self._since = now
