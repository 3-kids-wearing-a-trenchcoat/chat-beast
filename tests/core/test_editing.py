from typing import Any

import pytest

from chat_beast.core.beast import Beast, BeastSettings
from chat_beast.core.editing import (
    MAX_NAME_LENGTH,
    Edit,
    EditError,
    add_value,
    change_value,
    delete_value,
    image_of,
    place,
    uses,
)
from chat_beast.core.events import StandardEvent
from chat_beast.core.traits import TraitChange

DATA: dict[str, Any] = {
    "traits": {
        "mood": {
            "values": ["neutral", "happy", "angry"],
            "default": "neutral",
            "groups": [
                {
                    "name": "Thanks",
                    "mode": {"type": "turns"},
                    "triggers": [{"type": "follow", "value": "happy", "lasts_seconds": 60}],
                },
                {
                    "name": "Others",
                    "mode": {"type": "interrupt"},
                    "triggers": [
                        {"type": "raid", "value": "angry", "lasts_seconds": 60},
                        {
                            "type": "emotes",
                            "lasts_seconds": 60,
                            "emotes": {"PogChamp": "happy", "BabyRage": "angry"},
                        },
                    ],
                },
            ],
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
}
SETTINGS = BeastSettings.model_validate(DATA)
POG = StandardEvent(kind="chat", emotes=("PogChamp",))
RAGE = StandardEvent(kind="chat", emotes=("BabyRage",))
RAID = StandardEvent(kind="raid")
FOLLOW = StandardEvent(kind="follow")


def change(value: str, name: str, image: str | None = None, default: bool = False) -> Edit:
    return change_value(SETTINGS, "mood", value, name, image, default)


def apply(beast: Beast, edit: Edit, now: float = 1) -> list[TraitChange]:
    return beast.change(edit.settings, edit.renamed, edit.groups, now)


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
    assert [trigger.possible_values() for trigger in settings.traits["mood"].triggers] == [
        {"happy"},
        {"furious"},
        {"happy", "furious"},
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
    assert (raid.group, [event.kind for event in raid.events]) == ("Others", ["raid"])
    assert (emotes.group, [event.text for event in emotes.events]) == ("Others", ["BabyRage"])
    assert uses(SETTINGS, "mood", "neutral") == []


def test_deleting_a_mood_can_switch_its_uses() -> None:
    settings = delete_value(SETTINGS, "mood", "angry", "neutral").settings
    assert settings.traits["mood"].values == ("neutral", "happy")
    assert len(settings.layers[0].images) == 2
    assert [trigger.possible_values() for trigger in settings.traits["mood"].triggers] == [
        {"happy"},
        {"neutral"},
        {"happy", "neutral"},
    ]


def test_deleting_a_mood_can_delete_its_uses() -> None:
    settings = delete_value(SETTINGS, "mood", "angry", None).settings
    follow, emotes = settings.traits["mood"].triggers
    assert (follow.type, emotes.type) == ("follow", "emotes")
    assert emotes.possible_values() == {"happy"}


def test_an_emote_trigger_without_emotes_left_is_deleted() -> None:
    settings = delete_value(SETTINGS, "mood", "angry", None).settings
    settings = delete_value(settings, "mood", "happy", None).settings
    assert settings.traits["mood"].triggers == []
    assert len(settings.traits["mood"].groups) == 2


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
    def test_requests_follow_a_rename(self) -> None:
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

    def test_an_edit_of_something_else_keeps_requests(self) -> None:
        beast = Beast(SETTINGS)
        beast.handle(POG, 0)
        assert apply(beast, place(SETTINGS, {"x_percent": 0})) == []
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
