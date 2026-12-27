"""Edits to a beast's settings, such as renaming a mood or moving a trigger.

An edit gives new settings and says how the old ones map to them, so that the running beast can take
it on without losing what chat asked for (ADR 0023).
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import TypeAdapter, ValidationError

from chat_beast.core.beast import BeastSettings
from chat_beast.core.events import StandardEvent
from chat_beast.core.meter import MeterSettings
from chat_beast.core.modes import ModeSettings
from chat_beast.core.rules import Rule
from chat_beast.core.traits import TraitSettings
from chat_beast.core.triggers import Group, TriggerSettings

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
    for trigger in data["triggers"]:
        if trigger["trait"] == trait:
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

    kept = [
        position
        for position, trigger in enumerate(data["triggers"])
        if trigger["trait"] != trait or _change_trigger(trigger, replace)
    ]
    data["triggers"] = [data["triggers"][position] for position in kept]
    data["rules"] = [
        rule
        for rule in data["rules"]
        if rule["when"]["trait"] != trait or _change_rule(rule, replace)
    ]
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


def place_meter(settings: BeastSettings, trait: str, placement: Mapping[str, float]) -> Edit:
    """Change the fields of the vote meter's placement that are given."""
    data = settings.model_dump()
    meter = data["traits"][trait]["meter"]
    meter["placement"] = {**meter["placement"], **placement}
    return _edit("Moved or resized the vote meter", settings, data)


def change_mode(
    settings: BeastSettings, trait: str, mode: ModeSettings, meter: MeterSettings
) -> Edit:
    """Change how a trait is decided, and when its vote meter shows. Switching to another decision
    mode drops the live requests."""
    before = settings.traits[trait].mode
    data = settings.model_dump()
    data["traits"][trait]["mode"] = mode.model_dump()
    data["traits"][trait]["meter"] = meter.model_dump()
    if mode.type != before.type:
        description = f"Switched to the {mode.type} mode"
    elif mode != before:
        description = f"Changed the {mode.type} mode"
    else:
        description = "Changed when the vote meter shows"
    return _edit(description, settings, data)


def replace_beast(settings: BeastSettings, new: BeastSettings, description: str) -> Edit:
    """Put another beast in this one's place, which has nothing to do with it: all requests and
    overrides are dropped, even for values of the same name."""
    traits = settings.traits.keys() | new.traits.keys()
    return Edit(description, settings, new, {trait: {} for trait in traits}, {})


def make_trigger(data: Mapping[str, Any]) -> TriggerSettings:
    """A trigger from its fields, as in the config file."""
    try:
        return _TRIGGER.validate_python(data)
    except ValidationError as error:
        raise _edit_error(error) from error


def add_trigger(settings: BeastSettings, trigger: TriggerSettings) -> Edit:
    """Add a trigger at the top of its group."""
    ranked = _ranked(settings)
    ranked[trigger.group].insert(0, (None, trigger))
    return _edit_triggers("Added a trigger", settings, ranked)


def change_trigger(settings: BeastSettings, position: int, trigger: TriggerSettings) -> Edit:
    """Replace a trigger. It keeps its rank, unless it's now in another group: then it goes to the
    top of that one."""
    old = settings.triggers[position]
    ranked = _ranked(settings)
    index = ranked[old.group].index((position, old))
    del ranked[old.group][index]
    ranked[trigger.group].insert(index if trigger.group == old.group else 0, (position, trigger))
    return _edit_triggers("Changed a trigger", settings, ranked)


def delete_trigger(settings: BeastSettings, position: int) -> Edit:
    ranked = _ranked(settings)
    old = settings.triggers[position]
    ranked[old.group].remove((position, old))
    return _edit_triggers("Deleted a trigger", settings, ranked)


def move_trigger(settings: BeastSettings, position: int, group: Group, index: int) -> Edit:
    """Move a trigger to a place in its own group or, for a request, in the other request group."""
    trigger = settings.triggers[position]
    if group != trigger.group:
        if Group.OVERRIDES in (group, trigger.group):
            raise EditError("Open the trigger to make it an override or a request.")
        trigger = make_trigger({**trigger.model_dump(), "priority": group.name.lower()})
    ranked = _ranked(settings)
    old = settings.triggers[position]
    ranked[old.group].remove((position, old))
    ranked[group].insert(index, (position, trigger))
    return _edit_triggers("Moved a trigger", settings, ranked)


def position_of(settings: BeastSettings, trigger: TriggerSettings, position: int) -> int:
    """Where a trigger is now that was at this position before. An error if it's gone or changed,
    such as in another tab."""
    if settings.triggers[position : position + 1] == (trigger,):
        return position
    if trigger in settings.triggers:
        return settings.triggers.index(trigger)
    raise EditError("This trigger was changed or deleted meanwhile.")


def ranks_in_groups(settings: BeastSettings) -> dict[Group, list[int]]:
    """The positions of the triggers in each group, highest rank first."""
    return {
        group: [position for position, _ in entries if position is not None]
        for group, entries in _ranked(settings).items()
    }


def hidden_by(settings: BeastSettings, position: int) -> int | None:
    """The position of a trigger that always wins from this one, so that it never counts."""
    trigger = settings.triggers[position]
    for group, positions in ranks_in_groups(settings).items():
        for other_position in positions:
            if other_position == position:
                return None
            other = settings.triggers[other_position]
            # An event can give both an override and a request, so they don't hide each other.
            same_action = (group is Group.OVERRIDES) == (trigger.group is Group.OVERRIDES)
            if same_action and other.trait == trigger.trait and other.includes(trigger):
                return other_position
    return None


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

type _Ranked = dict[Group, list[tuple[int | None, TriggerSettings]]]
"""The triggers in each group with their old positions, which new ones don't have."""


def _ranked(settings: BeastSettings) -> _Ranked:
    ranked: _Ranked = {group: [] for group in Group}
    for position, trigger in enumerate(settings.triggers):
        ranked[trigger.group].append((position, trigger))
    return ranked


def _edit_triggers(description: str, before: BeastSettings, ranked: _Ranked) -> Edit:
    entries = [entry for group in Group for entry in ranked[group]]
    data = before.model_dump()
    data["triggers"] = [trigger.model_dump() for _, trigger in entries]
    moved = {old: new for new, (old, _) in enumerate(entries) if old is not None}
    return _edit(description, before, data, moved=moved)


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
    moved: Mapping[int, int] | None = None,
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
