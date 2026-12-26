from typing import Any

import pytest

from chat_beast.core.beast import Beast, BeastSettings
from chat_beast.core.editing import (
    MAX_NAME_LENGTH,
    Edit,
    EditError,
    add_value,
    change_mode,
    change_value,
    delete_value,
    image_of,
    place,
    uses,
)
from chat_beast.core.events import StandardEvent
from chat_beast.core.meter import MeterSettings
from chat_beast.core.modes import InstantSettings, VoteSettings
from chat_beast.core.traits import TraitChange

DATA: dict[str, Any] = {
    "traits": {
        "mood": {
            "values": ["neutral", "happy", "angry"],
            "default": "neutral",
            "mode": {"type": "instant", "minimum_seconds": 0},
        }
    },
    "layers": [
        {
            "name": "beast",
            "images": [
                {"show": "neutral.png"},
                {"when": {"mood": "happy"}, "show": "happy.png"},
                {"when": {"mood": "angry"}, "show": "angry.png"},
            ],
        }
    ],
    "triggers": [
        {"type": "raid", "trait": "mood", "value": "angry", "lasts_seconds": 60},
        {
            "type": "emotes",
            "trait": "mood",
            "lasts_seconds": 60,
            "emotes": {"PogChamp": "happy", "BabyRage": "angry"},
        },
        {
            "type": "follow",
            "trait": "mood",
            "value": "happy",
            "lasts_seconds": 60,
            "action": "override",
        },
    ],
}
SETTINGS = BeastSettings.model_validate(DATA)
POG = StandardEvent(kind="chat", emotes=("PogChamp",))
RAGE = StandardEvent(kind="chat", emotes=("BabyRage",))
RAID = StandardEvent(kind="raid")
FOLLOW = StandardEvent(kind="follow")


def change(value: str, name: str, image: str | None = None, default: bool = False) -> Edit:
    return change_value(SETTINGS, "mood", value, name, image, default)


def apply(beast: Beast, edit: Edit, now: float = 1) -> list[TraitChange]:
    return beast.change(edit.settings, edit.renamed, edit.moved, now)


def test_adding_a_mood() -> None:
    edit = add_value(SETTINGS, "mood", "  very   sleepy ", "sleepy.png", default=False)
    mood = edit.settings.traits["mood"]
    assert mood.values == ("neutral", "happy", "angry", "very sleepy")
    assert mood.default == "neutral"
    assert image_of(edit.settings, "mood", "very sleepy") == "sleepy.png"
    assert edit.description == 'Added "very sleepy"'


@pytest.mark.parametrize(
    ("name", "problem"),
    [
        (" ", "Give it a name"),
        ("HAPPY", "already one called"),
        ("a" * (MAX_NAME_LENGTH + 1), "at most"),
    ],
)
def test_a_bad_name_is_refused(name: str, problem: str) -> None:
    with pytest.raises(EditError, match=problem):
        add_value(SETTINGS, "mood", name, "new.png", default=False)
    with pytest.raises(EditError, match=problem):
        change("angry", name)


def test_renaming_updates_everything_that_uses_the_mood() -> None:
    settings = change("angry", "furious").settings
    assert settings.traits["mood"].values == ("neutral", "happy", "furious")
    assert [trigger.possible_values() for trigger in settings.triggers] == [
        {"furious"},
        {"happy", "furious"},
        {"happy"},
    ]
    assert image_of(settings, "mood", "furious") == "angry.png"


def test_only_the_case_of_a_name_can_be_changed() -> None:
    assert change("angry", "Angry").settings.traits["mood"].values[2] == "Angry"


def test_renaming_the_default_keeps_it_the_default() -> None:
    assert change("neutral", "calm").settings.traits["mood"].default == "calm"


@pytest.mark.parametrize("mood", ["neutral", "happy"])
def test_a_new_image_replaces_only_the_moods_own(mood: str) -> None:
    settings = change(mood, mood, image="new.png").settings
    images = {value: image_of(settings, "mood", value) for value in ("neutral", "happy", "angry")}
    old = {"neutral": "neutral.png", "happy": "happy.png", "angry": "angry.png"}
    assert images == {**old, mood: "new.png"}


def test_the_former_default_keeps_its_image() -> None:
    settings = change("happy", "happy", default=True).settings
    assert settings.traits["mood"].default == "happy"
    changed = change_value(settings, "mood", "happy", "happy", "new.png", default=True).settings
    assert image_of(changed, "mood", "happy") == "new.png"
    assert image_of(changed, "mood", "neutral") == "neutral.png"


def test_the_uses_of_a_mood_are_found() -> None:
    raid, emotes = uses(SETTINGS, "mood", "angry")
    assert (raid.position, [event.kind for event in raid.events]) == (0, ["raid"])
    assert (emotes.position, [event.text for event in emotes.events]) == (1, ["BabyRage"])
    assert uses(SETTINGS, "mood", "neutral") == []


def test_deleting_a_mood_can_switch_its_uses() -> None:
    settings = delete_value(SETTINGS, "mood", "angry", "neutral").settings
    assert settings.traits["mood"].values == ("neutral", "happy")
    assert len(settings.layers[0].images) == 2
    assert [trigger.possible_values() for trigger in settings.triggers] == [
        {"neutral"},
        {"happy", "neutral"},
        {"happy"},
    ]


def test_deleting_a_mood_can_delete_its_uses() -> None:
    edit = delete_value(SETTINGS, "mood", "angry", None)
    assert [trigger.type for trigger in edit.settings.triggers] == ["emotes", "follow"]
    assert edit.settings.triggers[0].possible_values() == {"happy"}
    assert edit.moved == {1: 0, 2: 1}


def test_an_emote_trigger_without_emotes_left_is_deleted() -> None:
    settings = delete_value(SETTINGS, "mood", "angry", None).settings
    settings = delete_value(settings, "mood", "happy", None).settings
    assert settings.triggers == ()


def test_the_default_mood_cannot_be_deleted() -> None:
    with pytest.raises(EditError, match="is the default"):
        delete_value(SETTINGS, "mood", "neutral", None)


def test_a_mood_that_is_gone_cannot_be_edited() -> None:
    with pytest.raises(EditError, match="doesn't exist anymore"):
        change("sleepy", "tired")
    with pytest.raises(EditError, match="doesn't exist anymore"):
        delete_value(SETTINGS, "mood", "sleepy", None)


def test_placing_the_beast() -> None:
    settings = place(SETTINGS, {"x_percent": 0}).settings
    assert (settings.placement.x_percent, settings.placement.y_percent) == (0, 100)
    with pytest.raises(EditError):
        place(SETTINGS, {"x_percent": 101})


class TestTheRunningBeast:
    def test_requests_and_overrides_follow_a_rename(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(POG, 0)
        assert apply(beast, change("happy", "joyful")) == []
        assert beast.values == {"mood": "joyful"}
        assert beast.tick(60) == [TraitChange("mood", "joyful", "neutral")]

    def test_a_deleted_mood_ends_at_once_and_older_requests_count_again(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(POG, 0)
        beast.handle(RAID, 0)
        edit = delete_value(SETTINGS, "mood", "angry", "neutral")
        assert apply(beast, edit) == [TraitChange("mood", "angry", "happy")]

    def test_an_override_follows_its_trigger(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(FOLLOW, 0)
        edit = delete_value(SETTINGS, "mood", "angry", None)
        assert apply(beast, edit) == []
        beast.handle(FOLLOW, 30)  # Replaces the earlier one instead of adding to it.
        assert beast.tick(89) == []
        assert beast.tick(90) == [TraitChange("mood", "happy", "neutral")]

    def test_an_edit_that_leaves_the_mode_alone_keeps_requests(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(POG, 0)
        assert apply(beast, place(SETTINGS, {"x_percent": 0})) == []
        assert beast.values == {"mood": "happy"}

    def test_another_mode_drops_requests_but_not_overrides(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(RAID, 0)
        beast.handle(FOLLOW, 0)
        edit = change_mode(SETTINGS, "mood", VoteSettings(type="vote"), MeterSettings())
        assert edit.description == "Switched to the vote mode"
        assert apply(beast, edit, now=30) == []
        assert beast.values == {"mood": "happy"}
        beast = Beast(SETTINGS)
        beast.handle(RAID, 0)
        assert apply(beast, edit) == [TraitChange("mood", "angry", "neutral")]

    def test_other_settings_for_the_same_mode_keep_requests(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(POG, 0)
        longer = InstantSettings(type="instant", minimum_seconds=5)
        edit = change_mode(SETTINGS, "mood", longer, MeterSettings())
        assert edit.description == "Changed the instant mode"
        assert apply(beast, edit) == []
        assert beast.values == {"mood": "happy"}

    def test_undoing_brings_everything_back(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(FOLLOW, 0)
        for edit in (change("happy", "joyful"), delete_value(SETTINGS, "mood", "angry", None)):
            apply(beast, edit)
            assert edit.undone().settings == SETTINGS
            assert apply(beast, edit.undone()) == []
            assert beast.values == {"mood": "happy"}
        assert beast.handle(RAGE, 61) == [TraitChange("mood", "happy", "angry")]
