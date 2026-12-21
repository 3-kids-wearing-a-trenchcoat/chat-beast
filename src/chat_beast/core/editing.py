"""Edits to a beast's settings, such as renaming a mood.

An edit gives new settings and says how the old ones map to them, so that the running beast can take
it on without losing what chat asked for (ADR 0023).
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from chat_beast.core.beast import BeastSettings
from chat_beast.core.events import StandardEvent
from chat_beast.core.traits import TraitSettings

MAX_NAME_LENGTH = 40


class EditError(Exception):
    """The edit can't be made. The message says why, in words meant for the streamer."""


@dataclass(frozen=True)
class Edit:
    description: str
    """What was done, e.g. 'Deleted "angry"'."""
    before: BeastSettings
    settings: BeastSettings
    renamed: Mapping[str, Mapping[str, str]]
    """For each trait, its old values that still exist, with their new names."""
    moved: Mapping[int, int]
    """The old positions of the triggers that still exist, with their new positions."""

    def undone(self) -> "Edit":
        """The edit that takes this one back."""
        return Edit(
            f"Undid: {self.description}",
            self.settings,
            self.before,
            {trait: _swapped(names) for trait, names in self.renamed.items()},
            _swapped(self.moved),
        )


@dataclass(frozen=True)
class Use:
    """A trigger that uses a value."""

    position: int
    """In the list of triggers, starting from 0."""
    events: tuple[StandardEvent, ...]
    """Examples of the events that make it ask for the value."""


def uses(settings: BeastSettings, trait: str, value: str) -> list[Use]:
    """The triggers that use a trait's value."""
    found = []
    for position, trigger in enumerate(settings.triggers):
        if trigger.trait == trait and value in trigger.possible_values():
            actions = [(event, trigger.match(event)) for event in trigger.examples()]
            events = tuple(event for event, action in actions if action and action.value == value)
            found.append(Use(position, events))
    return found


def image_of(settings: BeastSettings, trait: str, value: str) -> str | None:
    """The image that belongs to a value, or None if it has none."""
    values = {name: other.default for name, other in settings.traits.items()}
    return settings.layers[_layer_for(settings, trait)].image({**values, trait: value})


def add_value(settings: BeastSettings, trait: str, name: str, image: str, default: bool) -> Edit:
    name = _checked_name(settings, trait, name, current=None)
    data = settings.model_dump()
    data["traits"][trait]["values"] = [*settings.traits[trait].values, name]
    if default:
        data["traits"][trait]["default"] = name
    layer = data["layers"][_layer_for(settings, trait)]
    layer["images"] = [*layer["images"], {"show": image, "when": {trait: name}}]
    return _edit(f'Added "{name}"', settings, data)


def change_value(
    settings: BeastSettings, trait: str, value: str, name: str, image: str | None, default: bool
) -> Edit:
    """Rename a value, make it the default or, unless `image` is None, give it another image."""
    before = _existing(settings, trait, value)
    name = _checked_name(settings, trait, name, current=value)
    data = settings.model_dump()

    def rename(other: str) -> str:
        return name if other == value else other

    changed = data["traits"][trait]
    changed["values"] = [rename(other) for other in before.values]
    changed["default"] = name if default else rename(before.default)
    for trigger in data["triggers"]:
        if trigger["trait"] == trait:
            _change_trigger(trigger, rename)
    for layer in data["layers"]:
        for rule in layer["images"]:
            if trait in rule["when"]:
                rule["when"][trait] = rename(rule["when"][trait])
    if image is not None:
        _set_image(data["layers"][_layer_for(settings, trait)], trait, name, image, before, value)
    description = f'Changed "{value}"' if name == value else f'Renamed "{value}" to "{name}"'
    return _edit(description, settings, data, renamed={trait: {value: name}})


def delete_value(settings: BeastSettings, trait: str, value: str, replacement: str | None) -> Edit:
    """Delete a value. The triggers that use it switch to the replacement, or without one, they
    lose what refers to the value and are deleted if nothing is left."""
    before = _existing(settings, trait, value)
    if value == before.default:
        raise EditError(f'"{value}" is the default. Make another one the default first.')
    if replacement is not None:
        _existing(settings, trait, replacement)
    data = settings.model_dump()
    data["traits"][trait]["values"] = [other for other in before.values if other != value]

    def replace(other: str) -> str | None:
        return replacement if other == value else other

    kept = [
        position
        for position, trigger in enumerate(data["triggers"])
        if trigger["trait"] != trait or _change_trigger(trigger, replace)
    ]
    data["triggers"] = [data["triggers"][position] for position in kept]
    for layer in data["layers"]:
        layer["images"] = [rule for rule in layer["images"] if rule["when"].get(trait) != value]
    data["layers"] = [layer for layer in data["layers"] if layer["images"]]
    moved = {old: new for new, old in enumerate(kept)}
    return _edit(f'Deleted "{value}"', settings, data, deleted={trait: value}, moved=moved)


def place(settings: BeastSettings, placement: Mapping[str, float]) -> Edit:
    """Change the fields of the placement that are given."""
    data = settings.model_dump()
    data["placement"] = {**data["placement"], **placement}
    return _edit("Moved or resized the beast", settings, data)


def _edit(
    description: str,
    before: BeastSettings,
    data: dict[str, Any],
    renamed: Mapping[str, Mapping[str, str]] | None = None,
    deleted: Mapping[str, str] | None = None,
    moved: Mapping[int, int] | None = None,
) -> Edit:
    try:
        settings = BeastSettings.model_validate(data)
    except ValidationError as error:
        problems = (problem["msg"].removeprefix("Value error, ") for problem in error.errors())
        raise EditError("; ".join(problems)) from error
    names = {
        trait: {
            value: (renamed or {}).get(trait, {}).get(value, value)
            for value in old.values
            if value != (deleted or {}).get(trait)
        }
        for trait, old in before.traits.items()
    }
    if moved is None:
        moved = {position: position for position in range(len(before.triggers))}
    return Edit(description, before, settings, names, moved)


def _change_trigger(trigger: dict[str, Any], change: Callable[[str], str | None]) -> bool:
    """Change the values a trigger asks for, dropping those that become None. False if none are
    left."""
    if "emotes" in trigger:
        changed = {emote: change(value) for emote, value in trigger["emotes"].items()}
        trigger["emotes"] = {emote: value for emote, value in changed.items() if value is not None}
        return bool(trigger["emotes"])
    trigger["value"] = change(trigger["value"])
    return trigger["value"] is not None


def _set_image(
    layer: dict[str, Any], trait: str, name: str, image: str, before: TraitSettings, value: str
) -> None:
    rules = layer["images"]
    own = next((rule for rule in rules if rule["when"] == {trait: name}), None)
    if own is None and value == before.default:
        # The default value often has no rule of its own, but the one that always matches.
        own = next((rule for rule in rules if not rule["when"]), None)
    if own is None:
        layer["images"] = [*rules, {"show": image, "when": {trait: name}}]
    else:
        own["show"] = image


def _layer_for(settings: BeastSettings, trait: str) -> int:
    """The position of the first layer whose images depend on the trait, or else the first one."""
    for position, layer in enumerate(settings.layers):
        if any(trait in rule.when for rule in layer.images):
            return position
    return 0


def _existing(settings: BeastSettings, trait: str, value: str) -> TraitSettings:
    """The trait's settings. An error if the value was deleted meanwhile, such as in another tab."""
    if value not in settings.traits[trait].values:
        raise EditError(f'"{value}" doesn\'t exist anymore.')
    return settings.traits[trait]


def _checked_name(settings: BeastSettings, trait: str, name: str, current: str | None) -> str:
    name = " ".join(name.split())
    if not name:
        raise EditError("Give it a name.")
    if len(name) > MAX_NAME_LENGTH:
        raise EditError(f"The name can have at most {MAX_NAME_LENGTH} characters.")
    others = (other for other in settings.traits[trait].values if other != current)
    if name.casefold() in (other.casefold() for other in others):
        raise EditError(f'There\'s already one called "{name}".')
    return name


def _swapped[T](mapping: Mapping[T, T]) -> dict[T, T]:
    return {new: old for old, new in mapping.items()}
