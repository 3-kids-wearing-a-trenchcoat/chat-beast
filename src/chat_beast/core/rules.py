"""Rules about the beast's state that run commands in the stream bot (ADR 0037).

To add a type of condition or action, write its class and use it in `Rule`.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal, Self

from pydantic import Field, model_validator

from chat_beast.core.settings import Settings
from chat_beast.core.traits import TraitChange


class CommandError(Exception):
    """The bot can't run a command. The message says why, in words meant for the streamer."""


class TraitChanged(Settings):
    """A trait's value changed, from and to any value unless they're set."""

    type: Literal["trait_changed"]
    trait: str
    old: str | None = None
    new: str | None = None

    @model_validator(mode="after")
    def _check_values(self) -> Self:
        if self.old is not None and self.old == self.new:
            raise ValueError(f'a change from "{self.old}" to itself never happens')
        return self

    def matches(self, change: TraitChange) -> bool:
        return (
            change.trait == self.trait
            and self.old in (None, change.old)
            and self.new in (None, change.new)
        )

    def possible_values(self) -> set[str]:
        """The values that are set."""
        return {value for value in (self.old, self.new) if value is not None}

    def example(self, values: Sequence[str], default: str) -> TraitChange:
        """A change that matches, for testing. It needs the trait's values and its default."""

        def other_than(value: str | None) -> str:
            return next((other for other in (default, *values) if other != value), default)

        old = self.old or other_than(self.new)
        return TraitChange(self.trait, old, self.new or other_than(old))


class Command(Settings):
    """A command in the stream bot. Only the bot's adapter knows what the id means (ADR 0038)."""

    id: str | None = None
    """None until the streamer picks one of their own, such as in a beast someone shared."""
    name: str
    """Only for display."""


class RunCommand(Settings):
    """Run a command, which gets the change and the streamer's own values (ADR 0039)."""

    type: Literal["run_command"]
    command: Command
    values: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_names(self) -> Self:
        # Bots may ignore upper and lower case, as Mix It Up does.
        taken = {"trait", "old", "new"}
        for name in self.values:
            if not name.isalnum():
                raise ValueError(f'the name "{name}" can only have letters and digits')
            if name.casefold() in taken:
                raise ValueError(f'the name "{name}" is already used')
            taken.add(name.casefold())
        return self


class Rule(Settings):
    when: TraitChanged
    do: RunCommand
    cooldown_seconds: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    """How long it stays quiet after it ran (ADR 0040)."""


@dataclass(frozen=True)
class RuleRun:
    """A rule that applies, and the change that made it."""

    rule: Rule
    change: TraitChange

    @property
    def values(self) -> dict[str, str]:
        """Everything the command gets."""
        change = self.change
        return {
            "trait": change.trait,
            "old": change.old,
            "new": change.new,
            **self.rule.do.values,
        }


class LiveRules:
    """The rules, and the cooldowns that are running."""

    def __init__(self, rules: tuple[Rule, ...]) -> None:
        self._rules = rules
        self._cooldowns: list[tuple[Rule, float]] = []
        """When they end."""

    def change(self, rules: tuple[Rule, ...]) -> None:
        """Take on edited rules. One that changed starts without a cooldown."""
        self._rules = rules
        self._cooldowns = [entry for entry in self._cooldowns if entry[0] in rules]

    def runs(self, changes: Iterable[TraitChange], now: float) -> list[RuleRun]:
        """What to run after these changes."""
        self._cooldowns = [entry for entry in self._cooldowns if now < entry[1]]
        runs = []
        for change in changes:
            for rule in self._rules:
                if rule.do.command.id is None or not rule.when.matches(change):
                    continue
                if any(rule == cooling for cooling, _ in self._cooldowns):
                    continue
                if rule.cooldown_seconds is not None:
                    self._cooldowns.append((rule, now + rule.cooldown_seconds))
                runs.append(RuleRun(rule, change))
        return runs
