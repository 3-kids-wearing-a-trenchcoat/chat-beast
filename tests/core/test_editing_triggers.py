"""Edits to the ranked list of triggers (ADR 0027)."""

from typing import Any

import pytest

from chat_beast.core.beast import Beast, BeastSettings
from chat_beast.core.editing import (
    Edit,
    EditError,
    add_trigger,
    change_trigger,
    delete_trigger,
    hidden_by,
    make_trigger,
    move_trigger,
    position_of,
)
from chat_beast.core.events import StandardEvent
from chat_beast.core.traits import TraitChange
from chat_beast.core.triggers import CustomTrigger, Group, TriggerSettings


def custom(name: str, group: Group = Group.HIGH, value: str = "happy") -> TriggerSettings:
    data: dict[str, Any] = {
        "type": "custom",
        "name": name,
        "trait": "mood",
        "value": value,
        "lasts_seconds": 60,
    }
    if group is Group.OVERRIDES:
        return make_trigger({**data, "action": "override"})
    return make_trigger({**data, "priority": group.name.lower()})


def beast_with(*triggers: TriggerSettings) -> BeastSettings:
    return BeastSettings.model_validate(
        {
            "traits": {
                "mood": {
                    "values": ["neutral", "happy", "angry"],
                    "default": "neutral",
                    "mode": {"type": "instant", "minimum_seconds": 0},
                }
            },
            "layers": [{"name": "beast", "images": [{"show": "neutral.png"}]}],
            "triggers": [trigger.model_dump() for trigger in triggers],
        }
    )


# On purpose, this isn't sorted by group.
SETTINGS = beast_with(
    custom("low", Group.LOW),
    custom("high 1"),
    custom("override", Group.OVERRIDES),
    custom("high 2"),
)


def names(edit: Edit) -> list[str]:
    triggers = edit.settings.triggers
    return [trigger.name for trigger in triggers if isinstance(trigger, CustomTrigger)]


def event(name: str) -> StandardEvent:
    return StandardEvent(kind="custom", name=name)


def test_a_new_trigger_goes_to_the_top_of_its_group() -> None:
    edit = add_trigger(SETTINGS, custom("new"))
    assert names(edit) == ["override", "new", "high 1", "high 2", "low"]
    assert edit.moved == {2: 0, 1: 2, 3: 3, 0: 4}
    assert edit.undone().settings == SETTINGS


def test_a_changed_trigger_keeps_its_rank() -> None:
    edit = change_trigger(SETTINGS, 3, custom("changed"))
    assert names(edit) == ["override", "high 1", "changed", "low"]


def test_a_trigger_changed_to_another_group_goes_to_its_top() -> None:
    edit = change_trigger(SETTINGS, 3, custom("changed", Group.OVERRIDES))
    assert names(edit) == ["changed", "override", "high 1", "low"]


def test_moving_within_a_group() -> None:
    assert names(move_trigger(SETTINGS, 3, Group.HIGH, 0)) == [
        "override",
        "high 2",
        "high 1",
        "low",
    ]


def test_moving_to_the_other_request_group_changes_the_priority() -> None:
    edit = move_trigger(SETTINGS, 1, Group.LOW, 1)
    assert names(edit) == ["override", "high 2", "low", "high 1"]
    assert edit.settings.triggers[3].group is Group.LOW


@pytest.mark.parametrize(("position", "group"), [(1, Group.OVERRIDES), (2, Group.HIGH)])
def test_moving_into_or_out_of_the_overrides_is_refused(position: int, group: Group) -> None:
    with pytest.raises(EditError, match="Open the trigger"):
        move_trigger(SETTINGS, position, group, 0)


def test_deleting() -> None:
    edit = delete_trigger(SETTINGS, 1)
    assert names(edit) == ["override", "high 2", "low"]
    assert 1 not in edit.moved


def test_a_trigger_for_a_mood_that_is_gone_is_refused() -> None:
    with pytest.raises(EditError, match='no value called "sleepy"'):
        add_trigger(SETTINGS, custom("new", value="sleepy"))


def test_a_trigger_is_found_again_after_other_edits() -> None:
    trigger = SETTINGS.triggers[3]
    assert position_of(SETTINGS, trigger, 3) == 3
    assert position_of(delete_trigger(SETTINGS, 1).settings, trigger, 3) == 1
    with pytest.raises(EditError, match="meanwhile"):
        position_of(delete_trigger(SETTINGS, 3).settings, trigger, 3)


def test_equal_triggers_are_told_apart_by_their_position() -> None:
    twins = beast_with(custom("same"), custom("other"), custom("same"))
    assert position_of(twins, twins.triggers[2], 2) == 2
    assert names(change_trigger(twins, 2, custom("changed"))) == ["same", "other", "changed"]
    assert names(delete_trigger(twins, 2)) == ["same", "other"]


class TestTriggersThatNeverCount:
    def test_one_below_a_trigger_for_the_same_events(self) -> None:
        settings = beast_with(custom("same"), custom("other"), custom("same"))
        assert [hidden_by(settings, position) for position in range(3)] == [None, None, 0]

    def test_high_priority_ranks_above_low_wherever_it_is_listed(self) -> None:
        settings = beast_with(custom("same", Group.LOW), custom("same"))
        assert [hidden_by(settings, position) for position in range(2)] == [1, None]

    def test_an_override_does_not_hide_a_request(self) -> None:
        settings = beast_with(custom("same", Group.OVERRIDES), custom("same"))
        assert hidden_by(settings, 1) is None


class TestTheRunningBeast:
    def test_deleting_a_trigger_ends_its_override_but_not_its_requests(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(event("override"), 0)
        edit = delete_trigger(SETTINGS, 2)
        assert beast.change(edit.settings, edit.renamed, edit.moved, 1) == [
            TraitChange("mood", "happy", "neutral")
        ]
        beast = Beast(SETTINGS)
        beast.handle(event("high 1"), 0)
        edit = delete_trigger(SETTINGS, 1)
        assert beast.change(edit.settings, edit.renamed, edit.moved, 1) == []

    def test_reordering_overrides_changes_which_one_shows(self) -> None:
        settings = beast_with(
            custom("a", Group.OVERRIDES), custom("b", Group.OVERRIDES, value="angry")
        )
        beast = Beast(settings)
        beast.handle(event("a"), 0)
        beast.handle(event("b"), 0)
        assert beast.values == {"mood": "happy"}
        edit = move_trigger(settings, 1, Group.OVERRIDES, 0)
        assert beast.change(edit.settings, edit.renamed, edit.moved, 1) == [
            TraitChange("mood", "happy", "angry")
        ]
