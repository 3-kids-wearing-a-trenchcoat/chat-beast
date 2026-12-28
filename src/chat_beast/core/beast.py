"""The beast: takes standard events and the time, and reports what changed."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Self

from pydantic import Field, model_validator

from chat_beast.core.events import StandardEvent
from chat_beast.core.layers import Layer
from chat_beast.core.meter import MeterView
from chat_beast.core.placement import Placement
from chat_beast.core.requests import Request
from chat_beast.core.rules import LiveRules, Rule, RuleRun
from chat_beast.core.settings import Settings
from chat_beast.core.traits import Trait, TraitChange, TraitSettings


class BeastSettings(Settings):
    """Everything the streamer defines about a beast."""

    traits: dict[str, TraitSettings] = Field(min_length=1)
    layers: tuple[Layer, ...] = Field(min_length=1)
    rules: tuple[Rule, ...] = ()
    placement: Placement = Placement()

    @model_validator(mode="after")
    def _check_references(self) -> Self:
        for layer in self.layers:
            for image in layer.images:
                for trait, value in image.when.items():
                    self._check_value(trait, value, f'layer "{layer.name}", image "{image.show}"')
        for number, rule in enumerate(self.rules, start=1):
            self._check_trait(rule.when.trait, f"rule {number}")
            for value in sorted(rule.when.possible_values()):
                self._check_value(rule.when.trait, value, f"rule {number}")
        return self

    def _check_trait(self, trait: str, where: str) -> None:
        if trait not in self.traits:
            raise ValueError(f'{where}: there\'s no trait called "{trait}"')

    def _check_value(self, trait: str, value: str, where: str) -> None:
        self._check_trait(trait, where)
        if value not in self.traits[trait].values:
            raise ValueError(f'{where}: "{trait}" has no value called "{value}"')


@dataclass(frozen=True)
class Fired:
    """A trigger that an event fired, and what it asks for."""

    trait: str
    group: str
    """The name of the trigger's group."""
    request: Request


class Beast:
    """The beast's state. Every call includes the current time, in seconds, from any clock that
    never goes back."""

    def __init__(self, settings: BeastSettings) -> None:
        self._settings = settings
        self._traits = {name: Trait(trait) for name, trait in settings.traits.items()}
        self._rules = LiveRules(settings.rules)

    @property
    def placement(self) -> Placement:
        return self._settings.placement

    @property
    def values(self) -> dict[str, str]:
        """Each trait's current value."""
        return {name: trait.value for name, trait in self._traits.items()}

    @property
    def image_names(self) -> set[str]:
        """Every image it can show."""
        return {rule.show for layer in self._settings.layers for rule in layer.images}

    def images(self) -> list[str]:
        """The images to show, from the bottom layer to the top."""
        images = (layer.image(self.values) for layer in self._settings.layers)
        return [image for image in images if image is not None]

    def meters(self) -> list[MeterView]:
        """The vote meters that can show, one for each trait that has one."""
        return [
            MeterView(name, self._settings.traits[name].meter_placement, trait.bars())
            for name, trait in self._traits.items()
            if trait.has_meter
        ]

    def handle(self, event: StandardEvent, now: float) -> list[TraitChange]:
        """An event arrived."""
        return self._update(event, now)

    def tick(self, now: float) -> list[TraitChange]:
        """Time passed."""
        return self._update(None, now)

    def reset(self) -> list[TraitChange]:
        """Drop all requests, so every trait returns to its default value."""
        before = self.values
        for trait in self._traits.values():
            trait.reset()
        return self._changes_since(before)

    def change(
        self,
        settings: BeastSettings,
        new_names: Mapping[str, Mapping[str, str]],
        new_groups: Mapping[str, Mapping[int, int]],
        now: float,
    ) -> list[TraitChange]:
        """Take on edited settings, keeping what chat asked for.

        For each trait, `new_names` has the values that still exist, and `new_groups` the old and
        new positions of its groups.
        """
        # A value that only got a new name hasn't changed.
        before = {name: new_names[name].get(value, value) for name, value in self.values.items()}
        self._settings = settings
        self._traits = {
            name: self._traits.get(name) or Trait(trait) for name, trait in settings.traits.items()
        }
        for name, trait in self._traits.items():
            trait.change(settings.traits[name], new_names[name], new_groups[name])
            trait.tick(now)
        self._rules.change(settings.rules)
        return self._changes_since(before)

    def rule_runs(self, changes: Iterable[TraitChange], now: float) -> list[RuleRun]:
        """The rules that these changes make apply. It starts their cooldowns, so ask only once."""
        return self._rules.runs(changes, now)

    def fired(self, event: StandardEvent) -> tuple[Fired, ...]:
        """The triggers that this event fires, highest first."""
        return tuple(
            Fired(name, group.name, request)
            for name, trait in self._settings.traits.items()
            for group in trait.groups
            for request in group.requests(event)
        )

    def _update(self, event: StandardEvent | None, now: float) -> list[TraitChange]:
        before = self.values
        for trait in self._traits.values():
            trait.tick(now)
            if event:
                trait.handle(event, now)
        return self._changes_since(before)

    def _changes_since(self, before: dict[str, str]) -> list[TraitChange]:
        return [
            TraitChange(name, before[name], new)
            for name, new in self.values.items()
            if new != before.get(name, new)  # A new trait hasn't changed.
        ]
