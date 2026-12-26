from typing import Any

import pytest

from chat_beast.core.beast import Beast, BeastSettings
from chat_beast.core.editing import (
    EditError,
    add_rule,
    change_rule,
    change_value,
    delete_rule,
    delete_value,
    make_rule,
    rules_using,
)
from chat_beast.core.events import StandardEvent
from chat_beast.core.rules import LiveRules, Rule
from chat_beast.core.traits import TraitChange

ANGRY = TraitChange("mood", "neutral", "angry")
CALM = TraitChange("mood", "angry", "neutral")
SURPRISED = TraitChange("mood", "angry", "surprised")


def rule(
    old: str | None = None, new: str | None = None, name: str = "Red lights", **fields: Any
) -> Rule:
    return make_rule(
        {
            "when": {"type": "trait_changed", "trait": "mood", "old": old, "new": new},
            "do": {"type": "run_command", "command": {"id": name, "name": name}},
            **fields,
        }
    )


def with_values(**values: str) -> Rule:
    data = rule().model_dump()
    data["do"]["values"] = values
    return make_rule(data)


def make_settings(*rules: Rule) -> BeastSettings:
    return BeastSettings.model_validate(
        {
            "traits": {
                "mood": {
                    "values": ["neutral", "sleepy", "angry", "surprised"],
                    "default": "neutral",
                    "mode": {"type": "instant", "minimum_seconds": 0},
                }
            },
            "layers": [{"name": "beast", "images": [{"show": "neutral.png"}]}],
            "triggers": [
                {"type": "follow", "trait": "mood", "value": "angry", "lasts_seconds": 60},
                {
                    "type": "raid",
                    "trait": "mood",
                    "value": "surprised",
                    "lasts_seconds": 5,
                    "action": "override",
                },
            ],
            "rules": [rule.model_dump() for rule in rules],
        }
    )


class TestConditions:
    @pytest.mark.parametrize(
        ("condition", "applies"),
        [
            (rule(), [True, True, True]),
            (rule(new="angry"), [True, False, False]),
            (rule(old="angry"), [False, True, True]),
            (rule(old="angry", new="surprised"), [False, False, True]),
        ],
    )
    def test_a_change_can_be_narrowed_to_its_old_and_new_value(
        self, condition: Rule, applies: list[bool]
    ) -> None:
        assert [condition.when.matches(change) for change in (ANGRY, CALM, SURPRISED)] == applies

    def test_other_traits_do_not_count(self) -> None:
        assert not rule().when.matches(TraitChange("pose", "neutral", "angry"))

    @pytest.mark.parametrize(
        ("old", "new"),
        [
            (None, None),
            (None, "neutral"),
            (None, "sleepy"),
            ("neutral", None),
            ("angry", None),
            ("angry", "sleepy"),
        ],
    )
    def test_an_example_matches(self, old: str | None, new: str | None) -> None:
        when = rule(old, new).when
        example = when.example(["neutral", "sleepy", "angry"], "neutral")
        assert when.matches(example)
        assert example.old != example.new

    def test_a_change_to_the_same_value_is_a_mistake(self) -> None:
        with pytest.raises(EditError, match="never happens"):
            rule("angry", "angry")

    @pytest.mark.parametrize("trait, value", [("pose", None), ("pose", "angry"), ("mood", "shy")])
    def test_unknown_traits_and_values_are_mistakes(self, trait: str, value: str | None) -> None:
        data = make_settings(rule()).model_dump()
        data["rules"][0]["when"].update(trait=trait, new=value)
        with pytest.raises(ValueError, match="rule 1: "):
            BeastSettings.model_validate(data)


class TestValues:
    def test_a_command_gets_the_change_and_the_streamers_own_values(self) -> None:
        [run] = LiveRules((with_values(message="RUN!"),)).runs([ANGRY], 0)
        assert run.values == {
            "trait": "mood",
            "old": "neutral",
            "new": "angry",
            "message": "RUN!",
        }

    @pytest.mark.parametrize(
        ("names", "problem"),
        [
            (["my message"], "letters and digits"),
            ([""], "letters and digits"),
            (["Old"], "already used"),
            (["message", "Message"], "already used"),
        ],
    )
    def test_names_must_work_in_the_bot(self, names: list[str], problem: str) -> None:
        with pytest.raises(EditError, match=problem):
            with_values(**dict.fromkeys(names, "x"))


class TestCooldowns:
    def test_without_one_every_change_counts(self) -> None:
        rules = LiveRules((rule(),))
        assert [len(rules.runs([ANGRY], now)) for now in (0, 0, 1)] == [1, 1, 1]

    def test_changes_during_it_are_skipped(self) -> None:
        rules = LiveRules((rule(cooldown_seconds=30), rule(name="Other")))
        ran = [
            [run.rule.do.command.name for run in rules.runs([ANGRY], now)] for now in (0, 29, 30)
        ]
        assert ran == [["Red lights", "Other"], ["Other"], ["Red lights", "Other"]]

    def test_a_change_that_does_not_match_starts_none(self) -> None:
        rules = LiveRules((rule(new="angry", cooldown_seconds=30),))
        assert rules.runs([CALM], 0) == []
        assert len(rules.runs([ANGRY], 1)) == 1

    def test_editing_other_rules_keeps_it(self) -> None:
        quiet = rule(cooldown_seconds=30)
        rules = LiveRules((quiet,))
        rules.runs([ANGRY], 0)
        rules.change((rule(name="Other"), quiet))
        assert [run.rule.do.command.name for run in rules.runs([ANGRY], 1)] == ["Other"]


def test_a_rule_without_an_id_does_nothing() -> None:
    data = rule().model_dump()
    data["do"]["command"]["id"] = None
    assert LiveRules((make_rule(data),)).runs([ANGRY], 0) == []


def test_the_return_from_an_override_is_a_change_too() -> None:
    beast = Beast(make_settings(rule(new="angry"), rule(old="angry", name="Lights off")))
    ran = [
        run.rule.do.command.name
        for changes, now in (
            (beast.handle(StandardEvent(kind="follow"), 0), 0),
            (beast.handle(StandardEvent(kind="raid"), 10), 10),
            (beast.tick(15), 15),
        )
        for run in beast.rule_runs(changes, now)
    ]
    assert ran == ["Red lights", "Lights off", "Red lights"]


class TestEditing:
    def test_adding_changing_and_deleting(self) -> None:
        first, second, third = rule(), rule(new="angry"), rule(old="angry")
        settings = add_rule(make_settings(first), second).settings
        assert settings.rules == (first, second)
        settings = change_rule(settings, first, third).settings
        assert settings.rules == (third, second)
        assert delete_rule(settings, third).settings.rules == (second,)

    def test_a_rule_that_is_gone_cannot_be_edited(self) -> None:
        with pytest.raises(EditError, match="meanwhile"):
            change_rule(make_settings(rule()), rule(new="angry"), rule())
        with pytest.raises(EditError, match="meanwhile"):
            delete_rule(make_settings(), rule())

    def test_renaming_a_mood_updates_the_rules(self) -> None:
        settings = make_settings(rule(old="angry"), rule("sleepy", "angry"), rule(new="sleepy"))
        edit = change_value(settings, "mood", "angry", "furious", None, default=False)
        assert edit.settings.rules == (
            rule(old="furious"),
            rule("sleepy", "furious"),
            rule(new="sleepy"),
        )
        assert edit.undone().settings.rules == settings.rules

    def test_deleting_a_mood_deletes_its_rules_or_switches_them(self) -> None:
        settings = make_settings(rule(), rule(new="angry"), rule("sleepy", "angry"))
        assert rules_using(settings, "mood", "angry") == list(settings.rules[1:])
        assert delete_value(settings, "mood", "angry", None).settings.rules == (rule(),)
        switched = delete_value(settings, "mood", "angry", "surprised").settings.rules
        assert switched == (rule(), rule(new="surprised"), rule("sleepy", "surprised"))

    def test_a_switch_that_leaves_no_change_deletes_the_rule(self) -> None:
        settings = make_settings(rule("sleepy", "angry"))
        assert delete_value(settings, "mood", "angry", "sleepy").settings.rules == ()
