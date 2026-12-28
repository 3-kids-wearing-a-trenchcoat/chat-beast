"""Traits: the pieces of the beast's state that chat can influence, such as its mood."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self

from pydantic import Field, model_validator

from chat_beast.core.events import StandardEvent
from chat_beast.core.groups import GroupSettings, LiveGroup
from chat_beast.core.meter import Bar, MeterPlacement
from chat_beast.core.settings import Settings
from chat_beast.core.triggers import TriggerSettings


class TraitSettings(Settings):
    values: tuple[str, ...] = Field(min_length=1)
    default: str
    groups: tuple[GroupSettings, ...] = ()
    """The highest one with something to show wins (ADR 0054)."""
    meter_placement: MeterPlacement = MeterPlacement()

    @property
    def triggers(self) -> list[TriggerSettings]:
        """The triggers of all groups."""
        return [trigger for group in self.groups for trigger in group.triggers]

    @model_validator(mode="after")
    def _check_values(self) -> Self:
        if len(set(self.values)) < len(self.values):
            raise ValueError("the same value is listed twice")
        if self.default not in self.values:
            raise ValueError(f'the default "{self.default}" isn\'t one of the values')
        if len({group.name.casefold() for group in self.groups}) < len(self.groups):
            raise ValueError("two groups have the same name")
        for group in self.groups:
            for number, trigger in enumerate(group.triggers, start=1):
                for value in sorted(trigger.possible_values() - set(self.values)):
                    raise ValueError(
                        f'group "{group.name}", trigger {number} ({trigger.type}): there\'s no '
                        f'value called "{value}"'
                    )
        return self


@dataclass(frozen=True)
class TraitChange:
    """A trait's value changed, e.g. the mood from neutral to angry."""

    trait: str
    old: str
    new: str


class Trait:
    """Shows what its highest group with something to show wants, or else the default value.

    The other groups keep running meanwhile, so the time of their requests runs out too.
    """

    def __init__(self, settings: TraitSettings) -> None:
        self._settings = settings
        self._groups = [LiveGroup(group) for group in settings.groups]

    def handle(self, event: StandardEvent, now: float) -> None:
        for group in self._groups:
            if requests := group.settings.requests(event):
                group.request(requests, now)

    def change(
        self, settings: TraitSettings, new_names: Mapping[str, str], new_groups: Mapping[int, int]
    ) -> None:
        """Take on edited settings, keeping requests for values and in groups that still exist."""
        kept = {new: self._groups[old] for old, new in new_groups.items()}
        for position, live in kept.items():
            live.change(settings.groups[position], new_names)
        self._groups = [
            kept.get(position) or LiveGroup(group) for position, group in enumerate(settings.groups)
        ]
        self._settings = settings

    def reset(self) -> None:
        """Drop all requests, so the trait returns to its default value."""
        self._groups = [LiveGroup(group) for group in self._settings.groups]

    def tick(self, now: float) -> None:
        for group in self._groups:
            group.tick(now)

    @property
    def value(self) -> str:
        values = (group.value for group in self._groups)
        return next((value for value in values if value is not None), self._settings.default)

    @property
    def has_meter(self) -> bool:
        """Whether the vote meter can show, now or later."""
        return any(group.has_meter for group in self._groups)

    def bars(self) -> tuple[Bar, ...] | None:
        """What the vote meter shows, or None if it's hidden now.

        It belongs to the group that shows. While none does, a group can still want it there.
        """
        for group in self._groups:
            if group.value is not None:
                return group.bars(self.value)
        all_bars = (group.bars(self.value) for group in self._groups)
        return next((bars for bars in all_bars if bars is not None), None)
