"""The vote meter: shows chat how a vote stands (ADR 0029)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from pydantic import Field

from chat_beast.core.modes import Tally
from chat_beast.core.settings import Settings

MAX_BARS = 5


class MeterPlacement(Settings):
    """Relative to the overlay's page. The height follows from the number of bars."""

    width_percent: float = Field(default=20, gt=0, le=100)
    x_percent: float = Field(default=0, ge=0, le=100)
    """From 0, at the left edge, to 100, at the right edge."""
    y_percent: float = Field(default=100, ge=0, le=100)
    """From 0, at the top edge, to 100, at the bottom edge."""


class MeterSettings(Settings):
    show: Literal["never", "votes", "always"] = "votes"
    minimum_votes: int = Field(default=1, ge=1)
    """How many votes it takes to bring up the meter, if it shows when there are votes."""
    placement: MeterPlacement = MeterPlacement()


@dataclass(frozen=True)
class Bar:
    value: str
    votes: int
    current: bool
    """Whether it's the value the trait shows now."""


@dataclass(frozen=True)
class MeterView:
    """What the overlay shows of a trait's meter."""

    trait: str
    placement: MeterPlacement
    bars: tuple[Bar, ...] | None
    """Most votes first. None if the meter is hidden now."""


class Meter:
    """Decides when a trait's meter is up."""

    def __init__(self) -> None:
        self._is_up = False

    def update(self, settings: MeterSettings, tally: Tally | None) -> None:
        if tally is None or settings.show == "never":
            self._is_up = False
        elif settings.show == "always":
            self._is_up = True
        elif not self._is_up:
            self._is_up = tally.for_meter >= settings.minimum_votes
        else:
            # Not as soon as there are fewer than the minimum, or it would flicker.
            self._is_up = tally.for_meter > 0

    def bars(self, tally: Tally, current: str) -> tuple[Bar, ...] | None:
        if not self._is_up:
            return None
        return tuple(
            Bar(value, votes, value == current) for value, votes in _most_first(tally.votes)
        )


def _most_first(votes: Mapping[str, int]) -> list[tuple[str, int]]:
    # By name in a tie, so that bars don't swap places with every vote.
    return sorted(votes.items(), key=lambda entry: (-entry[1], entry[0]))[:MAX_BARS]
