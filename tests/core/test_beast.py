from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from chat_beast.core.beast import Beast, BeastSettings, Fired
from chat_beast.core.editing import replace_beast
from chat_beast.core.events import StandardEvent, User
from chat_beast.core.requests import Request
from chat_beast.core.traits import TraitChange

SETTINGS: dict[str, Any] = {
    "traits": {
        "mood": {
            "values": ["neutral", "happy", "angry"],
            "default": "neutral",
            "groups": [
                {
                    "name": "Redeems",
                    "mode": {"type": "replace"},
                    "triggers": [
                        {
                            "type": "redeem",
                            "lasts_seconds": 120,
                            "reward": "Make it angry",
                            "value": "angry",
                        }
                    ],
                },
                {
                    "name": "Emotes",
                    "mode": {"type": "vote", "minimum_seconds": 0},
                    "triggers": [
                        {"type": "emotes", "lasts_seconds": 30, "emotes": {"PogChamp": "happy"}}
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


def redeem(value: str, lasts_seconds: float = 30, reward: str = "Make it angry") -> dict[str, Any]:
    """A trigger that asks for this value. Without another reward, REDEEM fires it."""
    return {"type": "redeem", "reward": reward, "value": value, "lasts_seconds": lasts_seconds}


def group(mode: str, *triggers: dict[str, Any], **settings: object) -> dict[str, Any]:
    if mode != "turns":
        settings = {"minimum_seconds": 0, **settings}
    return {"mode": {"type": mode, **settings}, "triggers": triggers}


def beast_with(*groups: dict[str, Any]) -> Beast:
    settings: Any = deepcopy(SETTINGS)
    settings["traits"]["mood"]["groups"] = [
        {"name": f"Group {number}", **group} for number, group in enumerate(groups, start=1)
    ]
    return Beast(BeastSettings.model_validate(settings))


def reward(name: str) -> StandardEvent:
    return StandardEvent(kind="redeem", user=User(id="3"), reward=name)


MODES = ["turns", "replace", "interrupt", "vote"]


@pytest.mark.parametrize("mode", MODES)
class TestOneEventFiresSeveralTriggers:
    def test_the_first_one_in_a_group_wins(self, mode: str) -> None:
        beast = beast_with(group(mode, redeem("happy"), redeem("angry")))
        assert beast.handle(REDEEM, 0) == [TraitChange("mood", "neutral", "happy")]

    def test_all_groups_get_their_request(self, mode: str) -> None:
        beast = beast_with(group(mode, redeem("angry", 5)), group(mode, redeem("happy", 60)))
        assert beast.handle(REDEEM, 0) == [TraitChange("mood", "neutral", "angry")]
        assert beast.tick(5) == [TraitChange("mood", "angry", "happy")]
        assert beast.tick(60) == [TraitChange("mood", "happy", "neutral")]


@pytest.mark.parametrize("mode", MODES)
class TestRankedGroups:
    def test_a_higher_one_wins_until_it_is_done(self, mode: str) -> None:
        beast = beast_with(
            group("interrupt", redeem("angry", 5, "B")), group(mode, redeem("happy", 30, "A"))
        )
        beast.handle(reward("A"), 0)
        assert beast.handle(reward("B"), 1) == [TraitChange("mood", "happy", "angry")]
        assert beast.handle(reward("A"), 2) == []
        assert beast.tick(5.9) == []
        assert beast.tick(6) == [TraitChange("mood", "angry", "happy")]

    def test_requests_made_meanwhile_count_afterwards(self, mode: str) -> None:
        beast = beast_with(
            group(mode, redeem("angry", 5, "B")), group(mode, redeem("happy", 30, "A"))
        )
        beast.handle(reward("B"), 0)
        assert beast.handle(reward("A"), 1) == []
        assert beast.tick(5) == [TraitChange("mood", "angry", "happy")]

    def test_time_runs_out_while_covered(self, mode: str) -> None:
        beast = beast_with(
            group(mode, redeem("happy", 10, "A")), group(mode, redeem("angry", 5, "B"))
        )
        beast.handle(reward("A"), 0)
        assert beast.handle(reward("B"), 1) == []
        assert beast.tick(10) == [TraitChange("mood", "happy", "neutral")]


def test_turns_also_go_by_while_covered() -> None:
    beast = beast_with(
        group("interrupt", redeem("neutral", 7, "A")),
        group("turns", redeem("happy", 5, "B"), redeem("angry", 5, "C")),
    )
    beast.handle(reward("B"), 0)
    beast.handle(reward("C"), 0)
    beast.handle(reward("A"), 0)
    assert beast.tick(7) == [TraitChange("mood", "neutral", "angry")]
    assert beast.tick(10) == [TraitChange("mood", "angry", "neutral")]


def test_a_minimum_time_does_not_delay_a_higher_group() -> None:
    beast = beast_with(
        group("interrupt", redeem("angry", 5, "B")),
        group("interrupt", redeem("happy", 30, "A"), minimum_seconds=60),
    )
    beast.handle(reward("A"), 0)
    assert beast.handle(reward("B"), 1) == [TraitChange("mood", "happy", "angry")]
    assert beast.tick(6) == [TraitChange("mood", "angry", "happy")]


MOOD = ("traits", "mood")
GROUPS = (*MOOD, "groups")
REDEEM_TRIGGER = (*GROUPS, 0, "triggers", 0)


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        ((*MOOD, "default"), "sad", 'the default "sad" isn\'t one of the values'),
        ((*MOOD, "values"), ["neutral", "neutral"], "the same value is listed twice"),
        ((*GROUPS, 1, "name"), "REDEEMS", "two groups have the same name"),
        ((*GROUPS, 1, "name"), "", "at least 1 character"),
        ((*GROUPS, 0, "mode"), {"type": "dice"}, "'turns', 'replace', 'interrupt', 'vote'"),
        ((*GROUPS, 0, "mode"), {"type": "turns", "minimum_seconds": 3}, "Extra inputs"),
        ((*GROUPS, 1, "triggers", 0, "emotes"), {"LUL": "sad"}, 'no value called "sad"'),
        (
            (*REDEEM_TRIGGER, "value"),
            "sad",
            'group "Redeems", trigger 1 (redeem): there\'s no value called "sad"',
        ),
        ((*REDEEM_TRIGGER, "lasts_seconds"), 0, "greater than 0"),
        ((*REDEEM_TRIGGER, "priority"), "high", "Extra inputs"),
        (("layers", 0, "images", 1, "when"), {"mood": "sad"}, 'image "happy.png"'),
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


def test_a_beast_can_be_without_groups_or_triggers() -> None:
    assert beast_with().handle(REDEEM, 0) == []
    assert beast_with(group("vote")).handle(REDEEM, 0) == []


@pytest.mark.parametrize("mode", MODES)
def test_a_reset_drops_all_requests_at_once(mode: str) -> None:
    beast = beast_with(
        group(mode, redeem("angry", 60, "B")),
        group(mode, redeem("happy", 60, "A"), redeem("angry", 60, "A")),
    )
    beast.handle(reward("A"), 0)
    beast.handle(reward("B"), 1)
    assert beast.reset() == [TraitChange("mood", "angry", "neutral")]
    assert beast.tick(2) == []
    assert beast.reset() == []
    assert beast.handle(reward("A"), 3) == [TraitChange("mood", "neutral", "happy")]


def test_it_tells_which_triggers_an_event_fires() -> None:
    beast = beast_with(
        group("turns", redeem("happy"), redeem("angry", 5)),
        group("vote", redeem("happy", reward="Other")),
        group("replace", redeem("angry")),
    )
    who = ("", "id", "2")
    assert beast.fired(REDEEM) == (
        Fired("mood", "Group 1", Request("happy", 30, who)),
        Fired("mood", "Group 1", Request("angry", 5, who)),
        Fired("mood", "Group 3", Request("angry", 30, who)),
    )
    assert beast.fired(POG) == ()
    assert beast.values == {"mood": "neutral"}


class TestReplacingTheBeast:
    def replace(self, beast: Beast, before: BeastSettings, new: BeastSettings) -> list[TraitChange]:
        edit = replace_beast(before, new, "Imported it")
        changes = beast.change(edit.settings, edit.renamed, edit.groups, 10)
        undone = edit.undone()
        assert (undone.settings, undone.before) == (before, new)
        return changes

    def test_it_forgets_what_chat_asked_for(self) -> None:
        """Even though the new beast has the same mood and groups."""
        settings = BeastSettings.model_validate(SETTINGS)
        beast = Beast(settings)
        beast.handle(REDEEM, 0)
        assert self.replace(beast, settings, settings) == [TraitChange("mood", "angry", "neutral")]
        assert beast.tick(11) == []

    def test_the_new_beast_can_have_other_traits(self) -> None:
        data: Any = deepcopy(SETTINGS)
        data["traits"]["pose"] = {"values": ["sit", "stand"], "default": "sit"}
        one, two = BeastSettings.model_validate(SETTINGS), BeastSettings.model_validate(data)
        beast = Beast(one)
        assert self.replace(beast, one, two) == []
        assert beast.values == {"mood": "neutral", "pose": "sit"}
        assert self.replace(beast, two, one) == []
        assert beast.values == {"mood": "neutral"}
        assert beast.handle(REDEEM, 20) == [TraitChange("mood", "neutral", "angry")]
