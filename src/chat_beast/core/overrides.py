"""Overrides: values that a trait shows for a set time, whatever its decision mode says."""

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Override:
    value: str
    lifetime: float
    """In seconds."""


class LiveOverrides:
    """A trait's overrides until they expire. Time also runs out for the ones that don't show."""

    def __init__(self) -> None:
        self._entries: dict[int, tuple[float, str]] = {}
        """For each rank, when its override expires, and the value."""

    def set(self, override: Override, rank: int, now: float) -> None:
        """Add an override. The trigger with this rank can only have one, so it replaces any earlier
        one."""
        self._entries[rank] = (now + override.lifetime, override.value)

    def change(self, new_names: Mapping[str, str], new_ranks: Mapping[int, int]) -> None:
        """Rename the values and follow the triggers' ranks, dropping the overrides whose value or
        trigger is gone."""
        self._entries = {
            new_ranks[rank]: (expires, new_names[value])
            for rank, (expires, value) in self._entries.items()
            if value in new_names and rank in new_ranks
        }

    def drop_expired(self, now: float) -> None:
        self._entries = {rank: entry for rank, entry in self._entries.items() if now < entry[0]}

    def value(self) -> str | None:
        """The value of the override highest in the list of triggers, or None if there are none."""
        if not self._entries:
            return None
        return self._entries[min(self._entries)][1]
