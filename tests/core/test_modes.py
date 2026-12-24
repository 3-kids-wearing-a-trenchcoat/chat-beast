"""Decision modes, with the time passed in."""

from typing import get_args

import pytest

from chat_beast.core.modes import DecisionMode, InstantSettings, ModeSettings, Tally, VoteSettings
from chat_beast.core.requests import Priority, Request

LOW, HIGH = Priority.LOW, Priority.HIGH

ALL_MODES = [InstantSettings(type="instant"), VoteSettings(type="vote")]


def test_no_mode_is_forgotten_here() -> None:
    assert {type(settings) for settings in ALL_MODES} == set(get_args(get_args(ModeSettings)[0]))


def ask(value: str, lifetime: float = 30, priority: Priority = LOW, who: str = "ann") -> Request:
    return Request(value, priority, lifetime, ("twitch", "id", who))


def instant(minimum_seconds: float = 0) -> DecisionMode:
    return InstantSettings(type="instant", minimum_seconds=minimum_seconds).create()


@pytest.mark.parametrize("settings", ALL_MODES, ids=lambda settings: settings.type)
class TestEveryMode:
    """What every decision mode must do, whatever its rules."""

    def test_has_no_value_at_first(self, settings: ModeSettings) -> None:
        mode = settings.create()
        mode.tick(0)
        assert mode.value() is None

    def test_returns_to_no_value_once_requests_stop(self, settings: ModeSettings) -> None:
        mode = settings.create()
        for second in range(10):
            mode.request(ask("happy", 30, LOW, who=f"low{second}"), second)
            mode.request(ask("angry", 20, HIGH, who=f"high{second}"), second)
        assert mode.value() is not None
        for tenth in range(100, 1000):
            mode.tick(tenth / 10)
        assert mode.value() is None

    def test_a_late_tick_gives_the_same_result(self, settings: ModeSettings) -> None:
        mode = settings.create()
        mode.request(ask("happy", 30), 0)
        mode.tick(1000)
        assert mode.value() is None

    def test_a_single_request_wins(self, settings: ModeSettings) -> None:
        mode = settings.create()
        mode.request(ask("happy"), 0)
        assert mode.value() == "happy"

    def test_a_higher_level_takes_over_immediately(self, settings: ModeSettings) -> None:
        mode = settings.create()
        mode.request(ask("happy", priority=LOW), 0)
        mode.request(ask("angry", priority=HIGH), 0.1)
        assert mode.value() == "angry"

    def test_lower_levels_are_collected_meanwhile(self, settings: ModeSettings) -> None:
        mode = settings.create()
        mode.request(ask("angry", 10, HIGH), 0)
        mode.request(ask("happy", 30, LOW), 5)
        assert mode.value() == "angry"
        mode.tick(10)
        assert mode.value() == "happy"

    def test_a_lower_request_can_expire_while_waiting(self, settings: ModeSettings) -> None:
        mode = settings.create()
        mode.request(ask("angry", 10, HIGH), 0)
        mode.request(ask("happy", 2, LOW), 5)
        mode.tick(10)
        assert mode.value() is None

    def test_requests_follow_a_renamed_value(self, settings: ModeSettings) -> None:
        mode = settings.create()
        mode.request(ask("happy", 30), 0)
        mode.change_values({"happy": "joyful", "angry": "angry"})
        assert mode.value() == "joyful"
        mode.tick(29)
        assert mode.value() == "joyful"
        mode.tick(33)
        assert mode.value() is None

    def test_requests_for_a_deleted_value_are_dropped(self, settings: ModeSettings) -> None:
        mode = settings.create()
        mode.request(ask("happy", 60, who="ann"), 0)
        mode.request(ask("angry", 60, HIGH, who="bob"), 1)
        mode.change_values({"happy": "happy"})
        mode.tick(1)
        assert mode.value() == "happy"

    def test_new_settings_keep_the_requests(self, settings: ModeSettings) -> None:
        mode = settings.create()
        mode.request(ask("happy", 30), 0)
        mode.change_settings(settings.model_copy(update={"minimum_seconds": 40}))
        assert mode.value() == "happy"
        mode.tick(39)  # The request has expired, but the new minimum time holds the value.
        assert mode.value() == "happy"
        mode.tick(40)
        assert mode.value() is None


class TestInstant:
    def test_the_newest_request_wins(self) -> None:
        mode = instant()
        mode.request(ask("happy"), 0)
        mode.request(ask("angry"), 1)
        assert mode.value() == "angry"

    def test_the_previous_request_resumes_if_still_live(self) -> None:
        mode = instant()
        mode.request(ask("sleepy", lifetime=600), 0)
        mode.request(ask("angry", lifetime=30), 10)
        mode.tick(39.9)
        assert mode.value() == "angry"
        mode.tick(40)
        assert mode.value() == "sleepy"

    def test_has_no_display(self) -> None:
        assert instant().display() is None


class TestMinimumTime:
    def test_a_value_stays_and_the_newest_request_follows(self) -> None:
        mode = instant(minimum_seconds=3)
        mode.request(ask("happy"), 0)
        mode.request(ask("angry"), 1)
        mode.request(ask("sleepy"), 2)
        assert mode.value() == "happy"
        mode.tick(3)
        assert mode.value() == "sleepy"

    def test_a_request_that_expires_meanwhile_is_not_shown(self) -> None:
        mode = instant(minimum_seconds=3)
        mode.request(ask("happy"), 0)
        mode.request(ask("angry", lifetime=1), 1)
        mode.tick(3)
        assert mode.value() == "happy"

    def test_a_value_stays_even_if_its_request_expires_sooner(self) -> None:
        mode = instant(minimum_seconds=3)
        mode.request(ask("happy", lifetime=1), 0)
        mode.tick(2.9)
        assert mode.value() == "happy"
        mode.tick(3)
        assert mode.value() is None

    def test_repeating_the_current_value_does_not_restart_it(self) -> None:
        mode = instant(minimum_seconds=3)
        mode.request(ask("happy"), 0)
        mode.request(ask("happy"), 2)
        mode.request(ask("angry"), 3)
        assert mode.value() == "angry"


def vote(margin_percent: float = 10, minimum_seconds: float = 0) -> DecisionMode:
    return VoteSettings(
        type="vote", margin_percent=margin_percent, minimum_seconds=minimum_seconds
    ).create()


def votes(mode: DecisionMode, value: str, count: int, now: float, group: str = "") -> None:
    """Different chatters vote for a value."""
    for number in range(count):
        mode.request(ask(value, who=f"{group or value}{number}"), now)


class TestVote:
    def test_the_value_with_the_most_votes_wins(self) -> None:
        mode = vote()
        votes(mode, "angry", 2, now=0)
        votes(mode, "happy", 3, now=1)
        assert mode.value() == "happy"
        assert mode.display() == Tally({"angry": 2, "happy": 3}, for_meter=5)

    def test_a_new_vote_replaces_the_chatters_old_one(self) -> None:
        mode = vote()
        votes(mode, "happy", 3, now=0, group="fans")
        votes(mode, "angry", 2, now=1, group="fans")
        assert mode.display() == Tally({"happy": 1, "angry": 2}, for_meter=3)
        assert mode.value() == "angry"

    def test_spamming_does_not_help(self) -> None:
        mode = vote()
        votes(mode, "happy", 2, now=0)
        for second in range(1, 20):
            mode.request(ask("angry", who="spammer"), second)
        assert mode.value() == "happy"

    def test_repeating_a_vote_restarts_its_lifetime(self) -> None:
        mode = vote()
        mode.request(ask("happy", lifetime=30), 0)
        mode.request(ask("happy", lifetime=30), 20)
        mode.tick(49.9)
        assert mode.value() == "happy"
        mode.tick(50)
        assert mode.value() is None

    def test_a_chatter_has_one_vote_on_each_level(self) -> None:
        mode = vote()
        mode.request(ask("angry", 10, HIGH, who="ann"), 0)
        mode.request(ask("happy", 30, LOW, who="ann"), 1)
        assert mode.value() == "angry"
        mode.tick(10)
        assert mode.value() == "happy"

    def test_votes_without_a_known_sender_count_separately(self) -> None:
        mode = vote()
        votes(mode, "happy", 2, now=0)
        for _ in range(3):
            mode.request(Request("angry", LOW, 30), 1)
        assert mode.value() == "angry"

    def test_a_challenger_needs_the_margin(self) -> None:
        mode = vote(margin_percent=10)
        votes(mode, "happy", 20, now=0)
        votes(mode, "angry", 21, now=1)
        assert mode.value() == "happy"
        votes(mode, "angry", 22, now=2)
        assert mode.value() == "angry"

    def test_the_current_value_stays_in_a_tie(self) -> None:
        mode = vote(margin_percent=0)
        votes(mode, "happy", 2, now=0)
        votes(mode, "angry", 2, now=1)
        assert mode.value() == "happy"

    def test_the_most_recently_requested_of_tied_values_wins_without_a_current_one(self) -> None:
        mode = vote()
        mode.request(ask("sleepy", 10, HIGH, who="ann"), 0)
        votes(mode, "happy", 2, now=1)
        votes(mode, "angry", 2, now=2)
        mode.tick(10)
        assert mode.value() == "angry"

    def test_a_higher_level_gives_its_value_no_advantage_afterwards(self) -> None:
        mode = vote(margin_percent=10)
        mode.request(ask("angry", 10, HIGH, who="ann"), 0)
        votes(mode, "happy", 21, now=1)
        votes(mode, "angry", 20, now=2)
        mode.tick(10)
        assert mode.value() == "happy"

    def test_the_value_changes_when_votes_expire(self) -> None:
        mode = vote()
        votes(mode, "happy", 3, now=0)
        votes(mode, "angry", 2, now=10)
        assert mode.value() == "happy"
        mode.tick(30)
        assert mode.value() == "angry"

    def test_a_new_margin_counts_for_the_votes_there_are(self) -> None:
        mode = vote(margin_percent=100)
        votes(mode, "happy", 2, now=0, group="a")
        votes(mode, "angry", 3, now=1, group="b")
        assert mode.value() == "happy"
        mode.change_settings(VoteSettings(type="vote", margin_percent=10, minimum_seconds=0))
        mode.tick(2)
        assert mode.value() == "angry"
