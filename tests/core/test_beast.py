from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from chat_beast.core.beast import Beast, BeastSettings, TraitChange
from chat_beast.core.events import StandardEvent, User

SETTINGS: dict[str, Any] = {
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
        {
            "type": "emotes",
            "trait": "mood",
            "lasts_seconds": 30,
            "emotes": {"PogChamp": "happy"},
        },
        {
            "type": "redeem",
            "trait": "mood",
            "lasts_seconds": 120,
            "reward": "Make it angry",
            "value": "angry",
        },
    ],
}

POG = StandardEvent(kind="chat", user=User(id="1"), emotes=("PogChamp",))
REDEEM = StandardEvent(kind="redeem", user=User(id="2"), reward="Make it angry")


def test_starts_in_the_default_mood() -> None:
    beast = Beast(BeastSettings.model_validate(SETTINGS))
    assert beast.values == {"mood": "neutral"}
    assert beast.images() == ["neutral.png"]
    assert beast.tick(0) == []


def test_events_and_time_change_the_mood() -> None:
    beast = Beast(BeastSettings.model_validate(SETTINGS))
    assert beast.handle(POG, 0) == [TraitChange("mood", "neutral", "happy")]
    assert beast.images() == ["happy.png"]
    assert beast.handle(REDEEM, 10) == [TraitChange("mood", "happy", "angry")]
    assert beast.handle(POG, 125) == []
    assert beast.tick(130) == [TraitChange("mood", "angry", "happy")]
    assert beast.tick(155) == [TraitChange("mood", "happy", "neutral")]
    assert beast.images() == ["neutral.png"]


def test_an_event_without_a_matching_trigger_changes_nothing() -> None:
    beast = Beast(BeastSettings.model_validate(SETTINGS))
    assert beast.handle(StandardEvent(kind="raid"), 0) == []


def redeem(value: str, **fields: object) -> dict[str, Any]:
    """A trigger for the same reward as the others, asking for this value."""
    trigger = {"type": "redeem", "reward": "Make it angry", "trait": "mood", "value": value}
    return {**trigger, "lasts_seconds": 30, **fields}


def beast_with(*triggers: dict[str, Any], mode: str = "instant") -> Beast:
    settings: Any = deepcopy(SETTINGS)
    settings["traits"]["mood"]["mode"]["type"] = mode
    settings["triggers"] = triggers
    return Beast(BeastSettings.model_validate(settings))


@pytest.mark.parametrize("mode", ["instant", "vote"])
class TestOneEventFiresSeveralTriggers:
    def test_only_the_first_one_listed_counts(self, mode: str) -> None:
        beast = beast_with(redeem("happy"), redeem("angry", lasts_seconds=60), mode=mode)
        assert beast.handle(REDEEM, 0) == [TraitChange("mood", "neutral", "happy")]
        assert beast.tick(30) == [TraitChange("mood", "happy", "neutral")]

    def test_a_higher_priority_level_beats_the_order(self, mode: str) -> None:
        beast = beast_with(redeem("happy", priority="low"), redeem("angry"), mode=mode)
        assert beast.handle(REDEEM, 0) == [TraitChange("mood", "neutral", "angry")]


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("traits", "mood", "default"), "sad", 'the default "sad" isn\'t one of the values'),
        (("traits", "mood", "values"), ["neutral", "neutral"], "listed twice"),
        (("triggers", 0, "trait"), "pose", 'there\'s no trait called "pose"'),
        (("triggers", 0, "emotes"), {"LUL": "sad"}, '"mood" has no value called "sad"'),
        (("triggers", 1, "value"), "sad", 'trigger 2 (redeem): "mood" has no value called "sad"'),
        (("triggers", 1, "priority"), "urgent", 'a priority must be "low" or "high"'),
        (("triggers", 1, "lasts_seconds"), 0, "greater than 0"),
        (("layers", 0, "images", 1, "when"), {"mood": "sad"}, 'image "happy.png"'),
        (("traits", "mood", "mode"), {"type": "dice"}, "'instant', 'vote'"),
        (("layers", 0, "color"), "red", "Extra inputs"),
    ],
)
def test_mistakes_in_the_settings_are_explained(
    path: tuple[str | int, ...], value: object, message: str
) -> None:
    settings: Any = deepcopy(SETTINGS)
    target = settings
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ValidationError) as error:
        BeastSettings.model_validate(settings)
    assert message in str(error.value)
