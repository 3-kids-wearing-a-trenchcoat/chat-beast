"""Runs the commands of the streamer's rules in the stream bot, and remembers what went wrong."""

import logging
from collections.abc import Mapping, Sequence
from typing import Protocol

from chat_beast.core.rules import Command, CommandError, Rule, RuleRun

logger = logging.getLogger(__name__)


class Bot(Protocol):
    async def run_command(self, command: Command, values: Mapping[str, str]) -> None:
        """Run it, or raise a `CommandError`."""


class CommandRunner:
    """Commands that can't run are skipped, and the admin GUI shows why (ADR 0043)."""

    def __init__(self, bot: Bot) -> None:
        self._bot = bot
        self._problems: list[tuple[Rule, str]] = []
        """The rules whose command couldn't run the last time, the latest one last."""
        self._last_one_failed = False

    async def run(self, run: RuleRun) -> None:
        """Run a rule's command, because the rule applies or to test it."""
        problem = None
        try:
            await self._bot.run_command(run.rule.do.command, run.values)
        except CommandError as error:
            problem = str(error)
            logger.warning('The command "%s" didn\'t run: %s', run.rule.do.command.name, problem)
        self._problems = [entry for entry in self._problems if entry[0] != run.rule]
        if problem:
            self._problems.append((run.rule, problem))
        self._last_one_failed = problem is not None

    def problem(self, rule: Rule) -> str | None:
        """Why a rule's command couldn't run, or None if it did or hasn't been needed yet."""
        return next((problem for other, problem in self._problems if other == rule), None)

    def latest_problem(self, rules: Sequence[Rule]) -> str | None:
        """Why the last command couldn't run, or None if it did or its rule is gone."""
        if not self._last_one_failed or not self._problems:
            return None
        rule, problem = self._problems[-1]
        return problem if rule in rules else None
