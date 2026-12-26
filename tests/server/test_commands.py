"""Running the commands of rules, with a bot that does as it's told."""

import asyncio
from collections.abc import Mapping

from chat_beast.core.rules import Command, CommandError, Rule, RuleRun
from chat_beast.core.traits import TraitChange
from chat_beast.server.commands import CommandRunner


class FakeBot:
    def __init__(self) -> None:
        self.ran: list[tuple[str, Mapping[str, str]]] = []
        self.broken: set[str] = set()

    async def run_command(self, command: Command, values: Mapping[str, str]) -> None:
        if command.name in self.broken:
            raise CommandError(f"{command.name} is broken")
        self.ran.append((command.name, values))


def run_of(name: str) -> RuleRun:
    rule = Rule.model_validate(
        {
            "when": {"type": "trait_changed", "trait": "mood"},
            "do": {"type": "run_command", "command": {"id": name, "name": name}},
        }
    )
    return RuleRun(rule, TraitChange("mood", "happy", "angry"))


A, B = run_of("A"), run_of("B")


def test_the_bot_gets_the_command_and_its_values() -> None:
    bot = FakeBot()
    asyncio.run(CommandRunner(bot).run(A))
    assert bot.ran == [("A", {"trait": "mood", "old": "happy", "new": "angry"})]


def test_a_problem_stays_until_the_rules_command_runs() -> None:
    bot = FakeBot()
    runner = CommandRunner(bot)
    bot.broken = {"A"}
    asyncio.run(runner.run(A))
    asyncio.run(runner.run(B))
    assert (runner.problem(A.rule), runner.problem(B.rule)) == ("A is broken", None)
    bot.broken = set()
    asyncio.run(runner.run(A))
    assert runner.problem(A.rule) is None


def test_the_latest_problem_goes_once_any_command_runs() -> None:
    bot = FakeBot()
    runner = CommandRunner(bot)
    rules = [A.rule, B.rule]
    assert runner.latest_problem(rules) is None
    bot.broken = {"A"}
    asyncio.run(runner.run(A))
    assert runner.latest_problem(rules) == "A is broken"
    assert runner.latest_problem([B.rule]) is None  # The rule with the problem was deleted.
    asyncio.run(runner.run(B))
    assert runner.latest_problem(rules) is None
