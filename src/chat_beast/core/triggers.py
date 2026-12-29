"""Triggers: they match standard events and send a request to the trait they belong to.

To add a trigger type, write its class and add it to `TriggerSettings`.
"""

import unicodedata
from dataclasses import dataclass
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from chat_beast.core.events import Amount, StandardEvent
from chat_beast.core.requests import Request
from chat_beast.core.settings import Settings

Limit = Annotated[float | None, Field(gt=0, allow_inf_nan=False)]
"""The least or the most an event's amount can be. None if there's no limit."""


class _Trigger(Settings):
    lasts_seconds: float = Field(gt=0, allow_inf_nan=False)
    brings_up_meter: bool | None = None
    """Whether its votes bring up the vote meter. They do if it isn't set. Only used in a vote."""

    def possible_values(self) -> set[str]:
        """Every value the trigger can ask for."""
        raise NotImplementedError

    def includes(self, other: "TriggerSettings") -> bool:
        """Whether every event that fires the other trigger also fires this one."""
        raise NotImplementedError

    def examples(self) -> list[StandardEvent]:
        """Events that fire the trigger, one for each thing it reacts to, for testing the beast.

        They have no user, so in the vote mode each one is a vote of its own.
        """
        raise NotImplementedError

    def match(self, event: StandardEvent) -> Request | None:
        """What the trigger asks for when this event arrives, or None if it doesn't fire."""
        value = self._wanted_value(event)
        if value is None:
            return None
        return Request(
            value,
            self.lasts_seconds,
            event.requester,
            brings_up_meter=self.brings_up_meter is not False,
        )

    def _wanted_value(self, event: StandardEvent) -> str | None:
        """The value to ask for, or None if the event doesn't fire the trigger."""
        raise NotImplementedError


class EmotesTrigger(_Trigger):
    """Emotes or words in chat, each linked to a value. The last linked one in a message counts,
    whether or not the bot recognized it as an emote."""

    type: Literal["emotes"]
    emotes: dict[str, str] = Field(min_length=1)
    """Emote names or words, and the values they ask for."""
    ignore_case_and_punctuation: bool | None = None
    """Whether "Happy!" counts as "happy". It doesn't if it isn't set (ADR 0058)."""

    @model_validator(mode="after")
    def _names_differ(self) -> Self:
        if self.ignore_case_and_punctuation:
            seen: set[str] = set()
            for name in self.emotes:
                if name.casefold() in seen:
                    raise ValueError(f'"{name}" is listed twice, as capital letters are ignored.')
                seen.add(name.casefold())
        return self

    def possible_values(self) -> set[str]:
        return set(self.emotes.values())

    def examples(self) -> list[StandardEvent]:
        return [StandardEvent(kind="chat", text=emote, emotes=(emote,)) for emote in self.emotes]

    def includes(self, other: "TriggerSettings") -> bool:
        if not isinstance(other, EmotesTrigger):
            return False
        if other.ignore_case_and_punctuation and not self.ignore_case_and_punctuation:
            return False
        return all(self._linked_value(name) is not None for name in other.emotes)

    def _wanted_value(self, event: StandardEvent) -> str | None:
        if event.kind != "chat":
            return None
        # Bots don't list every emote, so the words in the message count too. They come first,
        # because they show which emote is last (ADR 0030).
        for names in ((event.text or "").split(), event.emotes):
            for name in reversed(names):
                value = self._linked_value(name)
                if value is not None:
                    return value
        return None

    def _linked_value(self, word: str) -> str | None:
        """The value linked to a word from chat."""
        if not self.ignore_case_and_punctuation:
            return self.emotes.get(word)
        fitting = [name for name in self.emotes if _is_within_punctuation(name, word)]
        # The longest one, so that "!sleep" isn't taken for "sleep" if both are linked.
        return self.emotes[max(fitting, key=len)] if fitting else None


def _is_within_punctuation(name: str, word: str) -> bool:
    """Whether the word is this name, apart from upper and lower case and from punctuation or
    symbols around it."""
    before, found, after = word.casefold().partition(name.casefold())
    return bool(found) and all(unicodedata.category(sign)[0] in "PS" for sign in before + after)


class _SingleValueTrigger(_Trigger):
    """A trigger that always asks for the same value."""

    value: str

    def possible_values(self) -> set[str]:
        return {self.value}

    def examples(self) -> list[StandardEvent]:
        return [self._example()]

    def _example(self) -> StandardEvent:
        raise NotImplementedError

    def _wanted_value(self, event: StandardEvent) -> str | None:
        return self.value if self._matches(event) else None

    def _matches(self, event: StandardEvent) -> bool:
        raise NotImplementedError


class RedeemTrigger(_SingleValueTrigger):
    """A channel point reward, matched by its name."""

    type: Literal["redeem"]
    reward: str = Field(min_length=1)

    def _example(self) -> StandardEvent:
        return StandardEvent(kind="redeem", reward=self.reward)

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "redeem" and _same_name(event.reward, self.reward)

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, RedeemTrigger) and _same_name(other.reward, self.reward)


class CheerTrigger(_SingleValueTrigger):
    type: Literal["cheer"]
    minimum_bits: Limit = None
    maximum_bits: Limit = None

    @model_validator(mode="after")
    def _check_limits(self) -> Self:
        self._limits.check()
        return self

    @property
    def _limits(self) -> "_Limits":
        return _Limits(self.minimum_bits, self.maximum_bits, "bits")

    def _example(self) -> StandardEvent:
        return StandardEvent(kind="cheer", amount=self._limits.example(100))

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "cheer" and self._limits.match(event)

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, CheerTrigger) and self._limits.include(other._limits)


class RaidTrigger(_SingleValueTrigger):
    type: Literal["raid"]
    minimum_viewers: Limit = None
    maximum_viewers: Limit = None

    @model_validator(mode="after")
    def _check_limits(self) -> Self:
        self._limits.check()
        return self

    @property
    def _limits(self) -> "_Limits":
        return _Limits(self.minimum_viewers, self.maximum_viewers, "viewers")

    def _example(self) -> StandardEvent:
        return StandardEvent(kind="raid", amount=self._limits.example(10))

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "raid" and self._limits.match(event)

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, RaidTrigger) and self._limits.include(other._limits)


class DonationTrigger(_SingleValueTrigger):
    """Any donation. Its amount doesn't matter, as most donations arrive without their currency
    (ADR 0057)."""

    type: Literal["donation"]

    def _example(self) -> StandardEvent:
        return StandardEvent(kind="donation")

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "donation"

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, DonationTrigger)


class SubTrigger(_SingleValueTrigger):
    type: Literal["sub"]

    def _example(self) -> StandardEvent:
        return StandardEvent(kind="sub")

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "sub"

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, SubTrigger)


class FollowTrigger(_SingleValueTrigger):
    type: Literal["follow"]

    def _example(self) -> StandardEvent:
        return StandardEvent(kind="follow")

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "follow"

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, FollowTrigger)


class CustomTrigger(_SingleValueTrigger):
    """An event of the streamer's own, matched by its name."""

    type: Literal["custom"]
    name: str = Field(min_length=1)

    def _example(self) -> StandardEvent:
        return StandardEvent(kind="custom", name=self.name)

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "custom" and _same_name(event.name, self.name)

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, CustomTrigger) and _same_name(other.name, self.name)


def _same_name(given: str | None, wanted: str | None) -> bool:
    """Whether two names are the same, apart from upper and lower case and spaces around them."""
    if given is None or wanted is None:
        return False
    return given.strip().casefold() == wanted.strip().casefold()


@dataclass(frozen=True)
class _Limits:
    """How large an event's amount has to be, both limits included."""

    minimum: float | None
    maximum: float | None
    unit: str

    @property
    def any(self) -> bool:
        return self.minimum is not None or self.maximum is not None

    def check(self) -> None:
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("the maximum must be at least as much as the minimum")

    def match(self, event: StandardEvent) -> bool:
        """Whether the event's amount is within the limits, if there are any, in the same unit."""
        if not self.any:
            return True
        amount = event.amount
        return (
            amount is not None
            and _same_name(amount.unit, self.unit)
            and (self.minimum is None or amount.value >= self.minimum)
            and (self.maximum is None or amount.value <= self.maximum)
        )

    def include(self, other: "_Limits") -> bool:
        """Whether every amount within the other limits, which have the same unit, is also within
        these."""
        above = self.minimum is None or (
            other.minimum is not None and self.minimum <= other.minimum
        )
        below = self.maximum is None or (
            other.maximum is not None and self.maximum >= other.maximum
        )
        return above and below

    def example(self, usual: float) -> Amount:
        """An amount within the limits, which is the usual one if possible."""
        value = usual
        if self.maximum is not None:
            value = min(value, self.maximum)
        if self.minimum is not None:
            # Without a maximum, the minimum itself shows best what it takes.
            value = self.minimum if self.maximum is None else max(value, self.minimum)
        return Amount(value=value, unit=self.unit)


TriggerSettings = Annotated[
    EmotesTrigger
    | RedeemTrigger
    | CheerTrigger
    | RaidTrigger
    | DonationTrigger
    | SubTrigger
    | FollowTrigger
    | CustomTrigger,
    Field(discriminator="type"),
]
"""Any type of trigger."""
