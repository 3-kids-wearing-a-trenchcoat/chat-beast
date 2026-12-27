"""Edits to the triggers and their groups (ADRs 0054 and 0055)."""

from typing import Any

import pytest

from chat_beast.core.beast import Beast, BeastSettings
from chat_beast.core.editing import (
    Edit,
    EditError,
    Place,
    add_group,
    add_trigger,
    change_group,
    change_trigger,
    delete_group,
    delete_trigger,
    hidden_by,
    make_trigger,
    move_group,
    move_trigger,
    place_of,
)
from chat_beast.core.events import StandardEvent
from chat_beast.core.modes import InterruptSettings, ReplaceSettings, TurnsSettings, VoteSettings
from chat_beast.core.traits import TraitChange
from chat_beast.core.triggers import CustomTrigger, TriggerSettings


def custom(name: str, value: str = "happy", lasts_seconds: float = 60) -> TriggerSettings:
    return make_trigger(
        {"type": "custom", "name": name, "value": value, "lasts_seconds": lasts_seconds}
    )


def beast_with(*groups: tuple[str, str, list[TriggerSettings]]) -> BeastSettings:
    """Groups with these names, decision modes and triggers."""
    data: list[dict[str, Any]] = [
        {
            "name": name,
            "mode": {"type": mode},
            "triggers": [trigger.model_dump() for trigger in triggers],
        }
        for name, mode, triggers in groups
    ]
    mood = {"values": ["neutral", "happy", "angry"], "default": "neutral", "groups": data}
    return BeastSettings.model_validate(
        {
            "traits": {"mood": mood},
            "layers": [{"name": "beast", "images": [{"show": "neutral.png"}]}],
        }
    )


SETTINGS = beast_with(
    ("Top", "turns", [custom("a")]),
    ("Middle", "replace", [custom("b"), custom("c")]),
    ("Bottom", "vote", [custom("d")]),
)
INTERRUPT = InterruptSettings(type="interrupt")


def names(settings: BeastSettings) -> dict[str, str]:
    """The names of the triggers in each group, one letter each."""
    return {
        group.name: "".join(
            trigger.name for trigger in group.triggers if isinstance(trigger, CustomTrigger)
        )
        for group in settings.traits["mood"].groups
    }


def event(name: str) -> StandardEvent:
    return StandardEvent(kind="custom", name=name)


def apply(beast: Beast, edit: Edit, now: float = 1) -> list[TraitChange]:
    return beast.change(edit.settings, edit.renamed, edit.groups, now)


class TestTriggers:
    def test_a_new_one_goes_to_the_top_of_its_group(self) -> None:
        edit = add_trigger(SETTINGS, "mood", "Middle", custom("x"))
        assert names(edit.settings) == {"Top": "a", "Middle": "xbc", "Bottom": "d"}
        assert edit.undone().settings == SETTINGS

    def test_a_changed_one_keeps_its_place(self) -> None:
        edit = change_trigger(SETTINGS, "mood", Place(1, 1), "Middle", custom("x"))
        assert names(edit.settings) == {"Top": "a", "Middle": "bx", "Bottom": "d"}

    def test_one_that_is_put_in_another_group_goes_to_its_top(self) -> None:
        edit = change_trigger(SETTINGS, "mood", Place(1, 1), "Bottom", custom("x"))
        assert names(edit.settings) == {"Top": "a", "Middle": "b", "Bottom": "xd"}

    @pytest.mark.parametrize(
        ("place", "to", "expected"),
        [
            (Place(1, 1), Place(1, 0), {"Top": "a", "Middle": "cb", "Bottom": "d"}),
            (Place(1, 0), Place(1, 1), {"Top": "a", "Middle": "cb", "Bottom": "d"}),
            (Place(1, 0), Place(2, 1), {"Top": "a", "Middle": "c", "Bottom": "db"}),
            (Place(0, 0), Place(1, 1), {"Top": "", "Middle": "bac", "Bottom": "d"}),
        ],
    )
    def test_moving(self, place: Place, to: Place, expected: dict[str, str]) -> None:
        assert names(move_trigger(SETTINGS, "mood", place, to).settings) == expected

    def test_deleting(self) -> None:
        edit = delete_trigger(SETTINGS, "mood", Place(1, 0))
        assert names(edit.settings) == {"Top": "a", "Middle": "c", "Bottom": "d"}

    def test_one_for_a_mood_that_is_gone_is_refused(self) -> None:
        with pytest.raises(EditError, match='no value called "sleepy"'):
            add_trigger(SETTINGS, "mood", "Top", custom("x", "sleepy"))

    def test_one_for_a_group_that_is_gone_is_refused(self) -> None:
        with pytest.raises(EditError, match="meanwhile"):
            add_trigger(SETTINGS, "mood", "Other", custom("x"))

    def test_one_is_found_again_after_other_edits(self) -> None:
        trigger, place = custom("c"), Place(1, 1)
        assert place_of(SETTINGS, "mood", trigger, place) == place
        fewer = delete_trigger(SETTINGS, "mood", Place(1, 0)).settings
        assert place_of(fewer, "mood", trigger, place) == Place(1, 0)
        elsewhere = move_group(SETTINGS, "mood", "Middle", 2).settings
        assert place_of(elsewhere, "mood", trigger, place) == Place(2, 1)
        with pytest.raises(EditError, match="meanwhile"):
            place_of(delete_trigger(SETTINGS, "mood", place).settings, "mood", trigger, place)

    def test_equal_ones_are_told_apart_by_their_place(self) -> None:
        twins = beast_with(("One", "turns", [custom("a"), custom("b"), custom("a")]))
        assert place_of(twins, "mood", custom("a"), Place(0, 2)) == Place(0, 2)


class TestGroups:
    def test_a_new_one_goes_to_the_top(self) -> None:
        edit = add_group(SETTINGS, "mood", "  New  one ", INTERRUPT)
        assert list(names(edit.settings)) == ["New one", "Top", "Middle", "Bottom"]
        assert edit.groups == {"mood": {0: 1, 1: 2, 2: 3}}
        assert edit.undone().groups == {"mood": {1: 0, 2: 1, 3: 2}}

    @pytest.mark.parametrize("name", ["", "middle", "x" * 41])
    def test_a_bad_name_is_refused(self, name: str) -> None:
        with pytest.raises(EditError):
            add_group(SETTINGS, "mood", name, INTERRUPT)
        with pytest.raises(EditError):
            change_group(SETTINGS, "mood", "Top", name, INTERRUPT)

    def test_only_the_case_of_a_name_can_be_changed(self) -> None:
        edit = change_group(SETTINGS, "mood", "Top", "TOP", TurnsSettings(type="turns"))
        assert names(edit.settings) == {"TOP": "a", "Middle": "bc", "Bottom": "d"}

    def test_moving(self) -> None:
        edit = move_group(SETTINGS, "mood", "Bottom", 0)
        assert names(edit.settings) == {"Bottom": "d", "Top": "a", "Middle": "bc"}
        assert edit.groups == {"mood": {2: 0, 0: 1, 1: 2}}

    def test_deleting_one_with_its_triggers(self) -> None:
        edit = delete_group(SETTINGS, "mood", "Middle", None)
        assert names(edit.settings) == {"Top": "a", "Bottom": "d"}
        assert edit.groups == {"mood": {0: 0, 2: 1}}

    @pytest.mark.parametrize(
        ("move_to", "expected"),
        [("Top", {"Top": "abc", "Bottom": "d"}), ("Bottom", {"Top": "a", "Bottom": "dbc"})],
    )
    def test_deleting_one_can_move_its_triggers(
        self, move_to: str, expected: dict[str, str]
    ) -> None:
        assert names(delete_group(SETTINGS, "mood", "Middle", move_to).settings) == expected

    def test_one_that_is_gone_cannot_be_edited(self) -> None:
        with pytest.raises(EditError, match="meanwhile"):
            change_group(SETTINGS, "mood", "Other", "New", INTERRUPT)
        with pytest.raises(EditError, match="meanwhile"):
            delete_group(SETTINGS, "mood", "Other", None)
        with pytest.raises(EditError, match="meanwhile"):
            delete_group(SETTINGS, "mood", "Top", "Other")
        with pytest.raises(EditError, match="meanwhile"):
            move_group(SETTINGS, "mood", "Other", 0)


class TestTriggersThatNeverCount:
    def hidden(self, mode: str, *triggers: TriggerSettings) -> list[int | None]:
        settings = beast_with(("One", mode, list(triggers)))
        [group] = settings.traits["mood"].groups
        return [hidden_by(group, rank) for rank in range(len(triggers))]

    @pytest.mark.parametrize(
        ("mode", "winner"), [("replace", 0), ("vote", 0), ("interrupt", 0), ("turns", None)]
    )
    def test_one_below_a_trigger_for_the_same_events(self, mode: str, winner: int | None) -> None:
        same = custom("same")
        assert self.hidden(mode, same, custom("other"), same) == [None, None, winner]

    def test_an_interrupted_one_counts_if_it_lasts_longer(self) -> None:
        short, long = custom("same", lasts_seconds=5), custom("same", lasts_seconds=60)
        assert self.hidden("interrupt", short, long) == [None, None]
        assert self.hidden("interrupt", long, short) == [None, 0]
        assert self.hidden("replace", short, long) == [None, 0]


class TestTheRunningBeast:
    def test_editing_triggers_leaves_what_is_active(self) -> None:
        for edit in (
            delete_trigger(SETTINGS, "mood", Place(1, 0)),
            move_trigger(SETTINGS, "mood", Place(1, 0), Place(0, 0)),
            add_trigger(SETTINGS, "mood", "Top", custom("x")),
        ):
            beast = Beast(SETTINGS)
            beast.handle(event("b"), 0)
            assert apply(beast, edit) == []
            assert beast.tick(59) == []
            assert beast.tick(60) == [TraitChange("mood", "happy", "neutral")]

    def test_reordering_groups_changes_which_one_shows(self) -> None:
        settings = beast_with(("A", "turns", [custom("a")]), ("B", "turns", [custom("b", "angry")]))
        beast = Beast(settings)
        beast.handle(event("a"), 0)
        beast.handle(event("b"), 0)
        assert beast.values == {"mood": "happy"}
        edit = move_group(settings, "mood", "B", 0)
        assert apply(beast, edit) == [TraitChange("mood", "happy", "angry")]
        assert apply(beast, edit.undone()) == [TraitChange("mood", "angry", "happy")]

    def test_another_decision_mode_drops_only_that_groups_requests(self) -> None:
        settings = beast_with(("A", "turns", [custom("a")]), ("B", "turns", [custom("b", "angry")]))
        beast = Beast(settings)
        beast.handle(event("a"), 0)
        beast.handle(event("b"), 0)
        edit = change_group(settings, "mood", "A", "A", VoteSettings(type="vote"))
        assert apply(beast, edit) == [TraitChange("mood", "happy", "angry")]

    def test_other_settings_and_a_new_name_keep_requests(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(event("b"), 0)
        longer = ReplaceSettings(type="replace", minimum_seconds=100)
        assert apply(beast, change_group(SETTINGS, "mood", "Middle", "New name", longer)) == []
        assert beast.tick(99) == []
        assert beast.tick(100) == [TraitChange("mood", "happy", "neutral")]

    def test_deleting_a_group_ends_what_it_shows(self) -> None:
        for move_to in (None, "Bottom"):
            beast = Beast(SETTINGS)
            beast.handle(event("b"), 0)
            edit = delete_group(SETTINGS, "mood", "Middle", move_to)
            assert apply(beast, edit) == [TraitChange("mood", "happy", "neutral")]
