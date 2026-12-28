"""Edits to a beast's settings, such as renaming a mood or moving a trigger.

An edit gives new settings and says how the old ones map to them, so that the running beast can take
it on without losing what chat asked for (ADR 0023).
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, NamedTuple

from pydantic import TypeAdapter, ValidationError

from chat_beast.core.beast import BeastSettings
from chat_beast.core.events import StandardEvent
from chat_beast.core.groups import GroupSettings
from chat_beast.core.modes import ModeSettings
from chat_beast.core.rules import Rule
from chat_beast.core.traits import TraitSettings
from chat_beast.core.triggers import TriggerSettings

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
    groups: Mapping[str, Mapping[int, int]]
    """For each trait, the old positions of its groups that still exist, with their new ones."""

    def undone(self) -> "Edit":
        """The edit that takes this one back."""
        return Edit(
            f"Undid: {self.description}",
            self.settings,
            self.before,
            {trait: _swapped(names) for trait, names in self.renamed.items()},
            {trait: _swapped(groups) for trait, groups in self.groups.items()},
        )


class Place(NamedTuple):
    """Where a trigger is. Both positions start from 0."""

    group: int
    rank: int
    """Inside the group."""


@dataclass(frozen=True)
class Use:
    """A trigger that uses a value."""

    group: str
    events: tuple[StandardEvent, ...]
    """Examples of the events that make it ask for the value."""


def uses(settings: BeastSettings, trait: str, value: str) -> list[Use]:
    """The triggers that use a trait's value."""
    found = []
    for group in settings.traits[trait].groups:
        for trigger in group.triggers:
            if value in trigger.possible_values():
                asked = [(event, trigger.match(event)) for event in trigger.examples()]
                events = tuple(event for event, one in asked if one and one.value == value)
                found.append(Use(group.name, events))
    return found


def rules_using(settings: BeastSettings, trait: str, value: str) -> list[Rule]:
    """The rules that wait for a trait to change from or to a value."""
    return [
        rule
        for rule in settings.rules
        if rule.when.trait == trait and value in rule.when.possible_values()
    ]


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
    for group in changed["groups"]:
        for trigger in group["triggers"]:
            _change_trigger(trigger, rename)
    for rule in data["rules"]:
        if rule["when"]["trait"] == trait:
            _change_rule(rule, rename)
    for layer in data["layers"]:
        for rule in layer["images"]:
            if trait in rule["when"]:
                rule["when"][trait] = rename(rule["when"][trait])
    if image is not None:
        _set_image(data["layers"][_layer_for(settings, trait)], trait, name, image, before, value)
    description = f'Changed "{value}"' if name == value else f'Renamed "{value}" to "{name}"'
    return _edit(description, settings, data, renamed={trait: {value: name}})


def delete_value(settings: BeastSettings, trait: str, value: str, replacement: str | None) -> Edit:
    """Delete a value. The triggers and rules that use it switch to the replacement. Without one,
    triggers lose what refers to the value and are deleted if nothing is left, and rules are
    deleted."""
    before = _existing(settings, trait, value)
    if value == before.default:
        raise EditError(f'"{value}" is the default. Make another one the default first.')
    if replacement is not None:
        _existing(settings, trait, replacement)
    data = settings.model_dump()
    data["traits"][trait]["values"] = [other for other in before.values if other != value]

    def replace(other: str) -> str | None:
        return replacement if other == value else other

    for group in data["traits"][trait]["groups"]:
        group["triggers"] = [
            trigger for trigger in group["triggers"] if _change_trigger(trigger, replace)
        ]
    data["rules"] = [
        rule
        for rule in data["rules"]
        if rule["when"]["trait"] != trait or _change_rule(rule, replace)
    ]
    for layer in data["layers"]:
        layer["images"] = [rule for rule in layer["images"] if rule["when"].get(trait) != value]
    data["layers"] = [layer for layer in data["layers"] if layer["images"]]
    return _edit(f'Deleted "{value}"', settings, data, deleted={trait: value})


def place(settings: BeastSettings, placement: Mapping[str, float]) -> Edit:
    """Change the fields of the placement that are given."""
    data = settings.model_dump()
    data["placement"] = {**data["placement"], **placement}
    return _edit("Moved or resized the beast", settings, data)


def place_meter(settings: BeastSettings, trait: str, placement: Mapping[str, float]) -> Edit:
    """Change the fields of the vote meter's placement that are given."""
    data = settings.model_dump()
    changed = data["traits"][trait]
    changed["meter_placement"] = {**changed["meter_placement"], **placement}
    return _edit("Moved or resized the vote meter", settings, data)


def replace_beast(settings: BeastSettings, new: BeastSettings, description: str) -> Edit:
    """Put another beast in this one's place, which has nothing to do with it: all requests are
    dropped, even for values of the same name."""
    nothing: dict[str, dict[Any, Any]] = {
        trait: {} for trait in settings.traits.keys() | new.traits.keys()
    }
    return Edit(description, settings, new, nothing, nothing)


def make_trigger(data: Mapping[str, Any]) -> TriggerSettings:
    """A trigger from its fields, as in the config file."""
    try:
        return _TRIGGER.validate_python(data)
    except ValidationError as error:
        raise _edit_error(error) from error


def add_trigger(settings: BeastSettings, trait: str, group: str, trigger: TriggerSettings) -> Edit:
    """Add a trigger at the top of a group."""
    triggers = _triggers(settings, trait)
    triggers[_position_of_group(settings, trait, group)].insert(0, trigger)
    return _edit_triggers("Added a trigger", settings, trait, triggers)


def change_trigger(
    settings: BeastSettings, trait: str, place: Place, group: str, trigger: TriggerSettings
) -> Edit:
    """Replace a trigger. It keeps its place, unless it's now in another group: then it goes to the
    top of that one."""
    to = _position_of_group(settings, trait, group)
    triggers = _triggers(settings, trait)
    del triggers[place.group][place.rank]
    triggers[to].insert(place.rank if to == place.group else 0, trigger)
    return _edit_triggers("Changed a trigger", settings, trait, triggers)


def delete_trigger(settings: BeastSettings, trait: str, place: Place) -> Edit:
    triggers = _triggers(settings, trait)
    del triggers[place.group][place.rank]
    return _edit_triggers("Deleted a trigger", settings, trait, triggers)


def move_trigger(settings: BeastSettings, trait: str, place: Place, to: Place) -> Edit:
    """Move a trigger to another place, in its own group or in another one."""
    triggers = _triggers(settings, trait)
    trigger = triggers[place.group].pop(place.rank)
    triggers[to.group].insert(to.rank, trigger)
    return _edit_triggers("Moved a trigger", settings, trait, triggers)


def place_of(settings: BeastSettings, trait: str, trigger: TriggerSettings, place: Place) -> Place:
    """Where a trigger is now that was at this place before. An error if it's gone or changed, such
    as in another tab."""
    places = [
        Place(group, rank)
        for group, triggers in enumerate(_triggers(settings, trait))
        for rank, other in enumerate(triggers)
        if other == trigger
    ]
    if not places:
        raise EditError("This trigger was changed or deleted meanwhile.")
    return place if place in places else places[0]


def hidden_by(group: GroupSettings, index: int) -> int | None:
    """The position of a trigger in the same group that always beats this one, so that this one
    never counts."""
    if group.mode.type == "turns":
        return None  # Everyone gets a turn.
    trigger = group.triggers[index]
    for position, other in enumerate(group.triggers[:index]):
        # If this one lasts longer, it shows after the interruption.
        returns = group.mode.type == "interrupt" and trigger.lasts_seconds > other.lasts_seconds
        if other.includes(trigger) and not returns:
            return position
    return None


def add_group(settings: BeastSettings, trait: str, name: str, mode: ModeSettings) -> Edit:
    """Add an empty group at the top."""
    name = _checked_group_name(settings, trait, name, current=None)
    groups = settings.traits[trait].groups
    return _edit_groups(
        f'Added the group "{name}"',
        settings,
        trait,
        [(None, GroupSettings(name=name, mode=mode)), *enumerate(groups)],
    )


def change_group(
    settings: BeastSettings, trait: str, group: str, name: str, mode: ModeSettings
) -> Edit:
    """Change a group's name and settings. Another decision mode drops its live requests."""
    position = _position_of_group(settings, trait, group)
    name = _checked_group_name(settings, trait, name, current=group)
    groups = list(settings.traits[trait].groups)
    groups[position] = groups[position].model_copy(update={"name": name, "mode": mode})
    return _edit_groups(f'Changed the group "{name}"', settings, trait, list(enumerate(groups)))


def delete_group(settings: BeastSettings, trait: str, group: str, move_to: str | None) -> Edit:
    """Delete a group. Its triggers go to the end of another group, or are deleted with it."""
    position = _position_of_group(settings, trait, group)
    groups = list(settings.traits[trait].groups)
    if move_to is not None:
        to = _position_of_group(settings, trait, move_to)
        triggers = (*groups[to].triggers, *groups[position].triggers)
        groups[to] = groups[to].model_copy(update={"triggers": triggers})
    kept = [entry for entry in enumerate(groups) if entry[0] != position]
    return _edit_groups(f'Deleted the group "{group}"', settings, trait, kept)


def move_group(settings: BeastSettings, trait: str, group: str, index: int) -> Edit:
    """Move a group to another place, starting from 0 at the top."""
    entries = list(enumerate(settings.traits[trait].groups))
    entries.insert(index, entries.pop(_position_of_group(settings, trait, group)))
    return _edit_groups(f'Moved the group "{group}"', settings, trait, entries)


def make_rule(data: Mapping[str, Any]) -> Rule:
    """A rule from its fields, as in the config file."""
    try:
        return Rule.model_validate(data)
    except ValidationError as error:
        raise _edit_error(error) from error


def add_rule(settings: BeastSettings, rule: Rule) -> Edit:
    return _edit_rules("Added a command", settings, [*settings.rules, rule])


def change_rule(settings: BeastSettings, old: Rule, new: Rule) -> Edit:
    position = _position_of_rule(settings, old)
    rules = [*settings.rules[:position], new, *settings.rules[position + 1 :]]
    return _edit_rules("Changed a command", settings, rules)


def delete_rule(settings: BeastSettings, rule: Rule) -> Edit:
    position = _position_of_rule(settings, rule)
    rules = [*settings.rules[:position], *settings.rules[position + 1 :]]
    return _edit_rules("Deleted a command", settings, rules)


_TRIGGER: TypeAdapter[TriggerSettings] = TypeAdapter(TriggerSettings)


def _triggers(settings: BeastSettings, trait: str) -> list[list[TriggerSettings]]:
    """The triggers of each group."""
    return [list(group.triggers) for group in settings.traits[trait].groups]


def _edit_triggers(
    description: str, before: BeastSettings, trait: str, triggers: list[list[TriggerSettings]]
) -> Edit:
    data = before.model_dump()
    for group, new in zip(data["traits"][trait]["groups"], triggers, strict=True):
        group["triggers"] = [trigger.model_dump() for trigger in new]
    return _edit(description, before, data)


def _position_of_group(settings: BeastSettings, trait: str, name: str) -> int:
    """An error if it's gone, such as in another tab."""
    names = [group.name for group in settings.traits[trait].groups]
    if name not in names:
        raise EditError(f'The group "{name}" was renamed or deleted meanwhile.')
    return names.index(name)


def _edit_groups(
    description: str,
    before: BeastSettings,
    trait: str,
    groups: Sequence[tuple[int | None, GroupSettings]],
) -> Edit:
    """Each group comes with its old position, which a new one doesn't have."""
    data = before.model_dump()
    data["traits"][trait]["groups"] = [group.model_dump() for _, group in groups]
    moved = {old: new for new, (old, _) in enumerate(groups) if old is not None}
    return _edit(description, before, data, groups={trait: moved})


def _position_of_rule(settings: BeastSettings, rule: Rule) -> int:
    """An error if it's gone or changed, such as in another tab. Equal rules are interchangeable."""
    if rule not in settings.rules:
        raise EditError("This rule was changed or deleted meanwhile.")
    return settings.rules.index(rule)


def _edit_rules(description: str, before: BeastSettings, rules: Sequence[Rule]) -> Edit:
    data = before.model_dump()
    data["rules"] = [rule.model_dump() for rule in rules]
    return _edit(description, before, data)


def _edit_error(error: ValidationError) -> EditError:
    problems = (problem["msg"].removeprefix("Value error, ") for problem in error.errors())
    return EditError("; ".join(problems))


def _edit(
    description: str,
    before: BeastSettings,
    data: dict[str, Any],
    renamed: Mapping[str, Mapping[str, str]] | None = None,
    deleted: Mapping[str, str] | None = None,
    groups: Mapping[str, Mapping[int, int]] | None = None,
) -> Edit:
    try:
        settings = BeastSettings.model_validate(data)
    except ValidationError as error:
        raise _edit_error(error) from error
    names = {
        trait: {
            value: (renamed or {}).get(trait, {}).get(value, value)
            for value in old.values
            if value != (deleted or {}).get(trait)
        }
        for trait, old in before.traits.items()
    }
    unmoved = {
        trait: {position: position for position in range(len(old.groups))}
        for trait, old in before.traits.items()
    }
    return Edit(description, before, settings, names, {**unmoved, **(groups or {})})


def _change_trigger(trigger: dict[str, Any], change: Callable[[str], str | None]) -> bool:
    """Change the values a trigger asks for, dropping those that become None. False if none are
    left."""
    if "emotes" in trigger:
        changed = {emote: change(value) for emote, value in trigger["emotes"].items()}
        trigger["emotes"] = {emote: value for emote, value in changed.items() if value is not None}
        return bool(trigger["emotes"])
    trigger["value"] = change(trigger["value"])
    return trigger["value"] is not None


def _change_rule(rule: dict[str, Any], change: Callable[[str], str | None]) -> bool:
    """Change the values a rule waits for. False if it can't apply anymore: one is gone, or both
    are now the same."""
    when = rule["when"]
    values = {side: change(when[side]) for side in ("old", "new") if when[side] is not None}
    when.update(values)
    return None not in values.values() and (when["old"] is None or when["old"] != when["new"])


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
    return _unused(name, settings.traits[trait].values, current)


def _checked_group_name(settings: BeastSettings, trait: str, name: str, current: str | None) -> str:
    return _unused(name, [group.name for group in settings.traits[trait].groups], current)


def _unused(name: str, taken: Sequence[str], current: str | None) -> str:
    """The name without needless spaces. An error if it can't be used."""
    name = " ".join(name.split())
    if not name:
        raise EditError("Give it a name.")
    if len(name) > MAX_NAME_LENGTH:
        raise EditError(f"The name can have at most {MAX_NAME_LENGTH} characters.")
    if name.casefold() in (other.casefold() for other in taken if other != current):
        raise EditError(f'There\'s already one called "{name}".')
    return name


def _swapped[T](mapping: Mapping[T, T]) -> dict[T, T]:
    return {new: old for old, new in mapping.items()}
