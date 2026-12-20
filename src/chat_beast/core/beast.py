"""The beast: takes standard events and the time, and reports what changed."""

from dataclasses import dataclass
from typing import Self

from pydantic import Field, model_validator

from chat_beast.core.events import StandardEvent
from chat_beast.core.layers import Layer
from chat_beast.core.overrides import Override
from chat_beast.core.requests import Request
from chat_beast.core.settings import Settings
from chat_beast.core.traits import Trait, TraitSettings
from chat_beast.core.triggers import TriggerSettings


class BeastSettings(Settings):
    """Everything the streamer defines about a beast."""

    traits: dict[str, TraitSettings] = Field(min_length=1)
    layers: tuple[Layer, ...] = Field(min_length=1)
    triggers: tuple[TriggerSettings, ...] = ()

    @model_validator(mode="after")
    def _check_references(self) -> Self:
        for number, trigger in enumerate(self.triggers, start=1):
            for value in sorted(trigger.possible_values()):
                self._check_value(trigger.trait, value, f"trigger {number} ({trigger.type})")
        for layer in self.layers:
            for rule in layer.images:
                for trait, value in rule.when.items():
                    self._check_value(trait, value, f'layer "{layer.name}", image "{rule.show}"')
        return self

    def _check_value(self, trait: str, value: str, where: str) -> None:
        if trait not in self.traits:
            raise ValueError(f'{where}: there\'s no trait called "{trait}"')
        if value not in self.traits[trait].values:
            raise ValueError(f'{where}: "{trait}" has no value called "{value}"')


@dataclass(frozen=True)
class TraitChange:
    """A trait's value changed, e.g. the mood from neutral to angry."""

    trait: str
    old: str
    new: str


class Beast:
    """The beast's state. Every call includes the current time, in seconds, from any clock that
    never goes back."""

    def __init__(self, settings: BeastSettings) -> None:
        self._settings = settings
        self._traits = {name: Trait(trait) for name, trait in settings.traits.items()}

    @property
    def values(self) -> dict[str, str]:
        """Each trait's current value."""
        return {name: trait.value for name, trait in self._traits.items()}

    def images(self) -> list[str]:
        """The images to show, from the bottom layer to the top."""
        images = (layer.image(self.values) for layer in self._settings.layers)
        return [image for image in images if image is not None]

    def handle(self, event: StandardEvent, now: float) -> list[TraitChange]:
        """An event arrived."""
        return self._update(event, now)

    def tick(self, now: float) -> list[TraitChange]:
        """Time passed."""
        return self._update(None, now)

    def _update(self, event: StandardEvent | None, now: float) -> list[TraitChange]:
        before = self.values
        for trait in self._traits.values():
            trait.tick(now)
        if event:
            self._fire_triggers(event, now)
        return [
            TraitChange(name, before[name], new)
            for name, new in self.values.items()
            if new != before[name]
        ]

    def _fire_triggers(self, event: StandardEvent, now: float) -> None:
        """Give each trait at most one override and one request (ADR 0017).

        The trigger listed first wins, except that a request on a higher level beats it.
        """
        overrides: dict[str, tuple[Override, int]] = {}
        requests: dict[str, Request] = {}
        for rank, trigger in enumerate(self._settings.triggers):
            action = trigger.match(event)
            if isinstance(action, Override):
                overrides.setdefault(trigger.trait, (action, rank))
            elif action is not None:
                best = requests.get(trigger.trait)
                if best is None or action.priority > best.priority:
                    requests[trigger.trait] = action
        for trait, (override, rank) in overrides.items():
            self._traits[trait].override(override, rank, now)
        for trait, request in requests.items():
            self._traits[trait].request(request, now)
