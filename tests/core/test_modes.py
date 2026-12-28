"""Decision modes, with the time passed in."""

from typing import get_args

import pytest

from chat_beast.core.modes import (
    DecisionMode,
    InterruptSettings,
    ModeSettings,
    ReplaceSettings,
    Tally,
    TurnsSettings,
    VoteSettings,
)
from chat_beast.core.requests import Request

ALL_MODES = [
    TurnsSettings(type="turns"),
    ReplaceSettings(type="replace"),
    InterruptSettings(type="interrupt"),
    VoteSettings(type="vote", minimum_seconds=0),
]
HOLDING_MODES = ALL_MODES[1:]


def test_no_mode_is_forgotten_here() -> None:
    assert {type(settings) for settings in ALL_MODES} == set(get_args(get_args(ModeSettings)[0]))


def ask(value: str, lifetime: float = 30, who: str = "ann") -> Request:
    return Request(value, lifetime, ("twitch", "id", who))


def send(mode: DecisionMode, now: float, *requests: Request) -> str | None:
    """One event with these requests, highest trigger first. Returns what shows then."""
    mode.request(requests, now)
    return mode.value()


def interrupt(minimum_seconds: float = 0) -> DecisionMode:
    return InterruptSettings(type="interrupt", minimum_seconds=minimum_seconds).create()


def at(mode: DecisionMode, now: float) -> str | None:
    mode.tick(now)
    return mode.value()


@pytest.mark.parametrize("settings", ALL_MODES, ids=lambda settings: settings.type)
class TestEveryMode:
    """What every decision mode must do, whatever its rules."""

    def test_has_no_value_at_first(self, settings: ModeSettings) -> None:
        assert at(settings.create(), 0) is None

    def test_returns_to_no_value_once_requests_stop(self, settings: ModeSettings) -> None:
        mode = settings.create()
        for second in range(10):
            send(mode, second, ask("happy", 30, f"a{second}"), ask("angry", 20, f"b{second}"))
        assert mode.value() is not None
        for tenth in range(100, 6000):
            mode.tick(tenth / 10)
        assert mode.value() is None

    def test_a_late_tick_gives_the_same_result(self, settings: ModeSettings) -> None:
        mode = settings.create()
        send(mode, 0, ask("happy", 30))
        assert at(mode, 1000) is None

    def test_a_single_request_wins(self, settings: ModeSettings) -> None:
        assert send(settings.create(), 0, ask("happy")) == "happy"

    def test_of_one_events_requests_the_first_one_wins(self, settings: ModeSettings) -> None:
        for requests in (
            (ask("happy"), ask("angry")),
            (Request("happy", 30), Request("angry", 30)),  # Nobody knows who sent these.
        ):
            mode = settings.create()
            assert send(mode, 0, *requests) == "happy"
            assert at(mode, 29) == "happy"

    def test_requests_follow_a_renamed_value(self, settings: ModeSettings) -> None:
        mode = settings.create()
        send(mode, 0, ask("happy", 30))
        mode.change_values({"happy": "joyful", "angry": "angry"})
        assert mode.value() == "joyful"
        assert at(mode, 29) == "joyful"
        assert at(mode, 30) is None

    def test_requests_for_a_deleted_value_are_dropped(self, settings: ModeSettings) -> None:
        mode = settings.create()
        send(mode, 0, ask("happy", 60))
        mode.change_values({"angry": "angry"})
        assert at(mode, 1) is None
        assert send(mode, 2, ask("angry", 60)) == "angry"

    def test_the_same_settings_keep_the_requests(self, settings: ModeSettings) -> None:
        mode = settings.create()
        send(mode, 0, ask("happy", 30))
        mode.change_settings(settings)
        assert at(mode, 29) == "happy"
        assert at(mode, 30) is None


@pytest.mark.parametrize("settings", HOLDING_MODES, ids=lambda settings: settings.type)
def test_a_new_minimum_time_counts_for_the_current_value(settings: ModeSettings) -> None:
    mode = settings.create()
    send(mode, 0, ask("happy", 30))
    mode.change_settings(settings.model_copy(update={"minimum_seconds": 40}))
    assert at(mode, 39) == "happy"  # The request has expired, but it's held.
    assert at(mode, 40) is None


class TestInterrupt:
    def test_the_newest_request_wins(self) -> None:
        mode = interrupt()
        send(mode, 0, ask("happy"))
        assert send(mode, 1, ask("angry")) == "angry"

    def test_the_previous_request_resumes_if_still_live(self) -> None:
        mode = interrupt()
        send(mode, 0, ask("sleepy", lifetime=600))
        send(mode, 10, ask("angry", lifetime=30))
        assert at(mode, 39.9) == "angry"
        assert at(mode, 40) == "sleepy"
        assert at(mode, 600) is None

    def test_one_events_other_request_shows_afterwards_if_it_lasts_longer(self) -> None:
        mode = interrupt()
        assert send(mode, 0, ask("happy", 5), ask("angry", 10)) == "happy"
        assert at(mode, 5) == "angry"
        assert at(mode, 10) is None

    def test_has_no_display(self) -> None:
        assert interrupt().display() is None


class TestReplace:
    def test_the_earlier_request_is_lost(self) -> None:
        mode = ReplaceSettings(type="replace").create()
        send(mode, 0, ask("sleepy", lifetime=600))
        assert send(mode, 10, ask("angry", lifetime=30)) == "angry"
        assert at(mode, 40) is None

    def test_one_events_other_request_is_lost(self) -> None:
        mode = ReplaceSettings(type="replace").create()
        assert send(mode, 0, ask("happy", 5), ask("angry", 10)) == "happy"
        assert at(mode, 5) is None


class TestTurns:
    def make(self) -> DecisionMode:
        return TurnsSettings(type="turns").create()

    def test_each_request_waits_for_the_ones_before(self) -> None:
        mode = self.make()
        send(mode, 0, ask("happy", 5))
        send(mode, 1, ask("angry", 5))
        send(mode, 2, ask("sleepy", 5))
        times = {4.9: "happy", 5: "angry", 9.9: "angry", 10: "sleepy", 14.9: "sleepy", 15: None}
        assert {now: at(mode, now) for now in times} == times

    def test_one_events_requests_all_show_in_order(self) -> None:
        mode = self.make()
        assert send(mode, 0, ask("happy", 5), ask("angry", 5)) == "happy"
        assert at(mode, 5) == "angry"
        assert at(mode, 10) is None

    def test_equal_requests_each_get_their_turn(self) -> None:
        mode = self.make()
        for _ in range(3):
            send(mode, 0, ask("happy", 5))
        assert at(mode, 14.9) == "happy"
        assert at(mode, 15) is None

    def test_a_late_tick_does_not_lengthen_the_line(self) -> None:
        mode = self.make()
        send(mode, 0, ask("happy", 5), ask("angry", 5), ask("sleepy", 5))
        assert at(mode, 11) == "sleepy"
        assert at(mode, 15) is None

    def test_a_request_after_a_pause_starts_right_away(self) -> None:
        mode = self.make()
        send(mode, 0, ask("happy", 5))
        assert send(mode, 100, ask("angry", 5)) == "angry"
        assert at(mode, 104.9) == "angry"
        assert at(mode, 105) is None

    def test_after_a_deleted_value_the_next_one_gets_its_whole_turn(self) -> None:
        mode = self.make()
        send(mode, 0, ask("happy", 60), ask("angry", 5), ask("happy", 60), ask("sleepy", 5))
        mode.change_values({"angry": "furious", "sleepy": "sleepy"})
        assert at(mode, 10) == "furious"
        assert at(mode, 15) == "sleepy"
        assert at(mode, 20) is None


class TestMinimumTime:
    def test_a_value_stays_and_the_newest_request_follows(self) -> None:
        mode = interrupt(minimum_seconds=3)
        send(mode, 0, ask("happy"))
        send(mode, 1, ask("angry"))
        send(mode, 2, ask("sleepy"))
        assert mode.value() == "happy"
        mode.tick(3)
        assert mode.value() == "sleepy"

    def test_a_request_that_expires_meanwhile_is_not_shown(self) -> None:
        mode = interrupt(minimum_seconds=3)
        send(mode, 0, ask("happy"))
        send(mode, 1, ask("angry", lifetime=1))
        mode.tick(3)
        assert mode.value() == "happy"

    def test_a_value_stays_even_if_its_request_expires_sooner(self) -> None:
        mode = interrupt(minimum_seconds=3)
        send(mode, 0, ask("happy", lifetime=1))
        mode.tick(2.9)
        assert mode.value() == "happy"
        mode.tick(3)
        assert mode.value() is None

    def test_repeating_the_current_value_does_not_restart_it(self) -> None:
        mode = interrupt(minimum_seconds=3)
        send(mode, 0, ask("happy"))
        send(mode, 2, ask("happy"))
        send(mode, 3, ask("angry"))
        assert mode.value() == "angry"


def vote(margin_percent: float = 10, minimum_seconds: float = 0) -> DecisionMode:
    return VoteSettings(
        type="vote", margin_percent=margin_percent, minimum_seconds=minimum_seconds
    ).create()


def votes(mode: DecisionMode, value: str, count: int, now: float, group: str = "") -> None:
    """Different chatters vote for a value."""
    for number in range(count):
        send(mode, now, ask(value, who=f"{group or value}{number}"))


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
            send(mode, second, ask("angry", who="spammer"))
        assert mode.value() == "happy"

    def test_repeating_a_vote_restarts_its_lifetime(self) -> None:
        mode = vote()
        send(mode, 0, ask("happy", lifetime=30))
        send(mode, 20, ask("happy", lifetime=30))
        mode.tick(49.9)
        assert mode.value() == "happy"
        mode.tick(50)
        assert mode.value() is None

    def test_votes_without_a_known_sender_count_separately(self) -> None:
        mode = vote()
        votes(mode, "happy", 2, now=0)
        for _ in range(3):
            send(mode, 1, Request("angry", 30))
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
        mode = vote(margin_percent=0)
        send(mode, 0, ask("sleepy", 10, who="ann"), ask("angry", 10, who="ann"))
        votes(mode, "happy", 1, now=1)
        votes(mode, "angry", 1, now=2)
        assert mode.value() == "sleepy"
        assert at(mode, 10) == "angry"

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
