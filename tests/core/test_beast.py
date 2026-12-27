from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from chat_beast.core.beast import Beast, BeastSettings, Fired
from chat_beast.core.editing import replace_beast
from chat_beast.core.events import StandardEvent, User
from chat_beast.core.overrides import Override
from chat_beast.core.requests import Priority, Request
from chat_beast.core.traits import TraitChange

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
    """A trigger that asks for this value. Without another reward, REDEEM fires it."""
    trigger = {"type": "redeem", "reward": "Make it angry", "trait": "mood", "value": value}
    return {**trigger, "lasts_seconds": 30, **fields}


def override(value: str, lasts_seconds: float, **fields: object) -> dict[str, Any]:
    return redeem(value, action="override", lasts_seconds=lasts_seconds, **fields)


def reward(name: str) -> StandardEvent:
    return StandardEvent(kind="redeem", user=User(id="3"), reward=name)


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

    def test_it_can_give_both_an_override_and_a_request(self, mode: str) -> None:
        beast = beast_with(redeem("happy"), override("angry", 5), mode=mode)
        assert beast.handle(REDEEM, 0) == [TraitChange("mood", "neutral", "angry")]
        assert beast.tick(5) == [TraitChange("mood", "angry", "happy")]

    def test_only_the_first_override_listed_counts(self, mode: str) -> None:
        beast = beast_with(override("happy", 5), override("angry", 10), mode=mode)
        assert beast.handle(REDEEM, 0) == [TraitChange("mood", "neutral", "happy")]
        assert beast.tick(5) == [TraitChange("mood", "happy", "neutral")]


class TestOverrides:
    def test_it_beats_every_request_and_then_ends(self) -> None:
        beast = beast_with(redeem("happy", reward="A"), override("angry", 5, reward="B"))
        beast.handle(reward("A"), 0)
        assert beast.handle(reward("B"), 1) == [TraitChange("mood", "happy", "angry")]
        assert beast.handle(reward("A"), 2) == []
        assert beast.tick(5.9) == []
        assert beast.tick(6) == [TraitChange("mood", "angry", "happy")]

    def test_requests_made_meanwhile_count_when_it_ends(self) -> None:
        beast = beast_with(redeem("happy", reward="A"), override("angry", 5, reward="B"))
        beast.handle(reward("B"), 0)
        assert beast.handle(reward("A"), 1) == []
        assert beast.tick(5) == [TraitChange("mood", "angry", "happy")]

    def test_the_minimum_time_of_the_mode_does_not_delay_it(self) -> None:
        settings: Any = deepcopy(SETTINGS)
        settings["traits"]["mood"]["mode"]["minimum_seconds"] = 60
        settings["triggers"] = [redeem("happy", reward="A"), override("angry", 5, reward="B")]
        beast = Beast(BeastSettings.model_validate(settings))
        beast.handle(reward("A"), 0)
        assert beast.handle(reward("B"), 1) == [TraitChange("mood", "happy", "angry")]
        assert beast.tick(6) == [TraitChange("mood", "angry", "happy")]

    def test_one_higher_in_the_list_covers_one_below(self) -> None:
        beast = beast_with(override("happy", 5, reward="A"), override("angry", 10, reward="B"))
        assert beast.handle(reward("B"), 0) == [TraitChange("mood", "neutral", "angry")]
        assert beast.handle(reward("A"), 3) == [TraitChange("mood", "angry", "happy")]
        assert beast.handle(reward("B"), 4) == []
        assert beast.tick(8) == [TraitChange("mood", "happy", "angry")]
        assert beast.tick(14) == [TraitChange("mood", "angry", "neutral")]

    def test_time_runs_out_while_covered(self) -> None:
        beast = beast_with(override("happy", 10, reward="A"), override("angry", 5, reward="B"))
        beast.handle(reward("A"), 0)
        assert beast.handle(reward("B"), 1) == []
        assert beast.tick(10) == [TraitChange("mood", "happy", "neutral")]

    def test_repeats_restart_the_time_and_do_not_add_up(self) -> None:
        beast = beast_with(override("angry", 5))
        for second in range(3):
            beast.handle(REDEEM, second)
        assert beast.tick(6.9) == []
        assert beast.tick(7) == [TraitChange("mood", "angry", "neutral")]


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
        (("triggers", 0, "action"), "explode", "'request' or 'override'"),
        (("triggers", 1), override("angry", 5, priority="high"), "an override has no priority"),
        (("triggers", 1), override("sad", 5), '"mood" has no value called "sad"'),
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


@pytest.mark.parametrize("mode", ["instant", "vote"])
def test_a_reset_drops_requests_and_overrides_at_once(mode: str) -> None:
    beast = beast_with(redeem("happy", reward="A"), override("angry", 60, reward="B"), mode=mode)
    beast.handle(reward("A"), 0)
    beast.handle(reward("B"), 1)
    assert beast.reset() == [TraitChange("mood", "angry", "neutral")]
    assert beast.tick(2) == []
    assert beast.reset() == []
    assert beast.handle(reward("A"), 3) == [TraitChange("mood", "neutral", "happy")]


def test_it_tells_which_triggers_an_event_fires() -> None:
    beast = beast_with(redeem("happy", priority="low"), redeem("angry"), override("happy", 5))
    assert beast.fired(REDEEM) == (
        Fired(1, "mood", Request("angry", Priority.HIGH, 30, ("", "id", "2"))),
        Fired(2, "mood", Override("happy", 5)),
    )
    assert beast.fired(POG) == ()
    assert beast.values == {"mood": "neutral"}


@pytest.mark.parametrize("mode", ["instant", "vote"])
class TestReplacingTheBeast:
    def replace(self, beast: Beast, before: BeastSettings, new: BeastSettings) -> list[TraitChange]:
        edit = replace_beast(before, new, "Imported it")
        changes = beast.change(edit.settings, edit.renamed, edit.moved, 10)
        undone = edit.undone()
        assert (undone.settings, undone.before) == (before, new)
        return changes

    def settings(self, mode: str, **traits: object) -> BeastSettings:
        data: Any = deepcopy(SETTINGS)
        data["traits"]["mood"]["mode"]["type"] = mode
        data["traits"] |= traits
        return BeastSettings.model_validate(data)

    def test_it_forgets_what_chat_asked_for(self, mode: str) -> None:
        """Even though the new beast has a mood of the same name."""
        settings = self.settings(mode)
        beast = Beast(settings)
        beast.handle(REDEEM, 0)
        assert self.replace(beast, settings, settings) == [TraitChange("mood", "angry", "neutral")]
        assert beast.tick(11) == []

    def test_it_ends_overrides(self, mode: str) -> None:
        data = {**self.settings(mode).model_dump(), "triggers": [override("angry", 60)]}
        settings = BeastSettings.model_validate(data)
        beast = Beast(settings)
        beast.handle(REDEEM, 0)
        assert self.replace(beast, settings, settings) == [TraitChange("mood", "angry", "neutral")]

    def test_the_new_beast_can_have_other_traits(self, mode: str) -> None:
        pose = {"values": ["sit", "stand"], "default": "sit", "mode": {"type": "instant"}}
        one, two = self.settings(mode), self.settings(mode, pose=pose)
        beast = Beast(one)
        assert self.replace(beast, one, two) == []
        assert beast.values == {"mood": "neutral", "pose": "sit"}
        assert self.replace(beast, two, one) == []
        assert beast.values == {"mood": "neutral"}
        assert beast.handle(REDEEM, 20) == [TraitChange("mood", "neutral", "angry")]
