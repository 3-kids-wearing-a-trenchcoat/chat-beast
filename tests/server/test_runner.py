"""The runner, with real but short times. Tests wait for a change, not for a fixed time."""

import asyncio
from collections.abc import Awaitable, Callable

import pytest

from chat_beast.core.beast import Beast, BeastSettings
from chat_beast.core.editing import change_value, place
from chat_beast.core.events import StandardEvent
from chat_beast.core.history import AcceptedEvent
from chat_beast.core.rules import RuleRun
from chat_beast.core.traits import TraitChange
from chat_beast.server import runner as runner_module
from chat_beast.server.runner import Output, Runner

EVENT = StandardEvent(kind="chat", emotes=("PogChamp",))
HAPPY = TraitChange("mood", "neutral", "happy")
NEUTRAL = TraitChange("mood", "happy", "neutral")


def make_settings(lasts_seconds: float) -> BeastSettings:
    trigger = {"type": "emotes", "emotes": {"PogChamp": "happy"}}
    group = {
        "name": "Emotes",
        "mode": {"type": "interrupt"},
        "triggers": [{**trigger, "lasts_seconds": lasts_seconds}],
    }
    return BeastSettings.model_validate(
        {
            "traits": {
                "mood": {
                    "values": ["neutral", "happy"],
                    "default": "neutral",
                    "groups": [group],
                }
            },
            "layers": [
                {
                    "name": "beast",
                    "images": [
                        {"show": "neutral.png"},
                        {"show": "happy.png", "when": {"mood": "happy"}},
                    ],
                }
            ],
        }
    )


def make_beast(lasts_seconds: float = 0.2) -> Beast:
    return Beast(make_settings(lasts_seconds))


def run(runner: Runner, test: Callable[[], Awaitable[None]]) -> None:
    async def main() -> None:
        running = asyncio.create_task(runner.run())
        try:
            async with asyncio.timeout(10):
                await test()
        finally:
            running.cancel()

    asyncio.run(main())


def collect[T](items: asyncio.Queue[T]) -> Output[T]:
    async def output(item: T) -> None:
        items.put_nowait(item)

    return output


def test_requests_expire_when_no_events_arrive() -> None:
    changes: asyncio.Queue[TraitChange] = asyncio.Queue()
    runner = Runner(make_beast(), [collect(changes)])

    async def test() -> None:
        assert runner.submit(EVENT)
        assert await changes.get() == HAPPY
        assert await changes.get() == NEUTRAL

    run(runner, test)


def test_the_picture_follows_the_beast() -> None:
    runner = Runner(make_beast())

    async def test() -> None:
        pictures = runner.picture.follow()
        assert (await anext(pictures)).images == ["neutral.png"]
        runner.submit(EVENT)
        assert (await anext(pictures)).images == ["happy.png"]
        assert (await anext(pictures)).images == ["neutral.png"]

    run(runner, test)


def test_slow_and_failing_outputs_hold_nothing_up() -> None:
    changes: asyncio.Queue[TraitChange] = asyncio.Queue()

    async def stuck(_: TraitChange) -> None:
        await asyncio.Event().wait()

    async def failing(_: TraitChange) -> None:
        raise RuntimeError("the bot isn't running")

    runner = Runner(make_beast(), [stuck, failing, collect(changes)])

    async def test() -> None:
        for _ in range(2):
            runner.submit(EVENT)
            assert await changes.get() == HAPPY
            assert await changes.get() == NEUTRAL

    run(runner, test)


def test_back_to_default_is_announced_and_shown() -> None:
    changes: asyncio.Queue[TraitChange] = asyncio.Queue()
    runner = Runner(make_beast(lasts_seconds=600), [collect(changes)])

    async def test() -> None:
        runner.submit(EVENT)
        assert await changes.get() == HAPPY
        assert runner.values == {"mood": "happy"}
        runner.back_to_default()
        assert runner.values == {"mood": "neutral"}
        assert await changes.get() == NEUTRAL
        assert (await anext(runner.picture.follow())).images == ["neutral.png"]

    run(runner, test)


def test_an_edit_changes_the_running_beast_at_once() -> None:
    changes: asyncio.Queue[TraitChange] = asyncio.Queue()
    beast = make_beast(lasts_seconds=600)
    runner = Runner(beast, [collect(changes)])
    settings = make_settings(lasts_seconds=600)

    async def test() -> None:
        runner.submit(EVENT)
        assert await changes.get() == HAPPY
        renamed = change_value(settings, "mood", "happy", "joyful", "joy.png", default=False)
        runner.apply(renamed)
        assert runner.values == {"mood": "joyful"}
        assert (await anext(runner.picture.follow())).images == ["joy.png"]
        runner.apply(place(renamed.settings, {"height_percent": 50}))
        assert (await anext(runner.picture.follow())).placement.height_percent == 50
        assert changes.empty()  # A new name isn't a new mood.

    run(runner, test)


def test_events_are_remembered_with_what_they_did() -> None:
    changes: asyncio.Queue[TraitChange] = asyncio.Queue()
    runner = Runner(make_beast(), [collect(changes)])

    async def test() -> None:
        runner.submit(StandardEvent(kind="follow"))
        runner.submit(EVENT, simulated=True)
        await changes.get()
        emote, follow = runner.history.newest(idle_chat=False)
        assert isinstance(emote, AcceptedEvent) and isinstance(follow, AcceptedEvent)
        assert (emote.event, emote.simulated, len(emote.fired)) == (EVENT, True, 1)
        assert (follow.event.kind, follow.simulated, follow.fired) == ("follow", False, ())

    run(runner, test)


def test_too_many_waiting_events_are_refused() -> None:
    runner = Runner(make_beast())
    accepted = [runner.submit(EVENT) for _ in range(runner_module.MAX_WAITING_EVENTS + 1)]
    assert accepted.count(False) == 1


class TestCommands:
    def make_beast(self) -> Beast:
        data = make_settings(lasts_seconds=600).model_dump()
        when = {"type": "trait_changed", "trait": "mood"}
        command = {"type": "run_command", "command": {"id": "1", "name": "Red lights"}}
        data["rules"] = [{"when": when, "do": command}]
        return Beast(BeastSettings.model_validate(data))

    def test_the_rules_commands_run_after_a_change(self) -> None:
        runs: asyncio.Queue[RuleRun] = asyncio.Queue()
        runner = Runner(self.make_beast(), run_command=collect(runs))

        async def test() -> None:
            runner.submit(EVENT)
            assert (await runs.get()).change == HAPPY
            runner.back_to_default()
            assert (await runs.get()).change == NEUTRAL

        run(runner, test)

    def test_commands_that_waited_too_long_are_skipped(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(runner_module, "MAX_COMMAND_DELAY_SECONDS", 0.2)
        started: asyncio.Queue[TraitChange] = asyncio.Queue()
        bot_answers = asyncio.Event()

        async def slow(rule_run: RuleRun) -> None:
            started.put_nowait(rule_run.change)
            await bot_answers.wait()

        runner = Runner(self.make_beast(), run_command=slow)

        async def test() -> None:
            runner.submit(EVENT)
            assert await started.get() == HAPPY
            runner.back_to_default()  # This one waits for too long.
            await asyncio.sleep(0.3)
            bot_answers.set()
            runner.submit(EVENT)
            assert await started.get() == HAPPY

        run(runner, test)
