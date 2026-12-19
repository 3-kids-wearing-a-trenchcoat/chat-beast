"""Decision modes, with the time passed in."""

import pytest

from chat_beast.core.modes import DecisionMode, InstantSettings, ModeSettings
from chat_beast.core.requests import Priority, Request

LOW, HIGH = Priority.LOW, Priority.HIGH

ALL_MODES = [InstantSettings(type="instant")]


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
