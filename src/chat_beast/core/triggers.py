"""Triggers: rules that match standard events and send a request or an override to a trait.

To add a trigger type, write its class and add it to `TriggerSettings`.
"""

from enum import IntEnum
from typing import Annotated, ClassVar, Literal, Self

from pydantic import Field, model_validator

from chat_beast.core.events import Amount, StandardEvent
from chat_beast.core.overrides import Override
from chat_beast.core.requests import Priority, PrioritySetting, Request
from chat_beast.core.settings import Settings

Minimum = Annotated[float | None, Field(gt=0, allow_inf_nan=False)]
"""The least an event's amount must be. None if every event counts."""


class Group(IntEnum):
    """The groups in the ranked list of triggers, highest first (ADR 0017)."""

    OVERRIDES = 0
    HIGH = 1
    LOW = 2


class _Trigger(Settings):
    trait: str
    lasts_seconds: float = Field(gt=0, allow_inf_nan=False)
    action: Literal["request", "override"] = "request"
    priority: PrioritySetting = None
    """Only for requests. If it isn't set, they get the type's default."""
    brings_up_meter: bool | None = None
    """Only for requests: whether they bring up the vote meter. They do if it isn't set."""
    default_priority: ClassVar[Priority] = Priority.HIGH

    @model_validator(mode="after")
    def _check_action(self) -> Self:
        if self.action == "override" and self.priority is not None:
            raise ValueError(
                "an override has no priority: the order of the triggers decides which one wins"
            )
        if self.action == "override" and self.brings_up_meter is not None:
            raise ValueError("an override isn't a vote, so it can't bring up the vote meter")
        return self

    @property
    def group(self) -> Group:
        if self.action == "override":
            return Group.OVERRIDES
        priority = self.priority or self.default_priority
        return Group.HIGH if priority is Priority.HIGH else Group.LOW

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

    def match(self, event: StandardEvent) -> Request | Override | None:
        """What the trigger does when this event arrives, or None if it doesn't fire."""
        value = self._wanted_value(event)
        if value is None:
            return None
        if self.action == "override":
            return Override(value, self.lasts_seconds)
        priority = self.priority or self.default_priority
        return Request(
            value,
            priority,
            self.lasts_seconds,
            event.requester,
            brings_up_meter=self.brings_up_meter is not False,
        )

    def _wanted_value(self, event: StandardEvent) -> str | None:
        """The value to ask for, or None if the event doesn't fire the trigger."""
        raise NotImplementedError


class EmotesTrigger(_Trigger):
    """Emotes in chat, each linked to a value. The last linked emote in a message counts, whether
    or not the bot recognized it as an emote."""

    type: Literal["emotes"]
    emotes: dict[str, str] = Field(min_length=1)
    """Emote names and the values they ask for."""
    default_priority: ClassVar[Priority] = Priority.LOW

    def possible_values(self) -> set[str]:
        return set(self.emotes.values())

    def examples(self) -> list[StandardEvent]:
        return [StandardEvent(kind="chat", text=emote, emotes=(emote,)) for emote in self.emotes]

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, EmotesTrigger) and other.emotes.keys() <= self.emotes.keys()

    def _wanted_value(self, event: StandardEvent) -> str | None:
        if event.kind != "chat":
            return None
        # Bots don't list every emote, so the words in the message count too. They come first,
        # because they show which emote is last (ADR 0030).
        for names in ((event.text or "").split(), event.emotes):
            for name in reversed(names):
                if name in self.emotes:
                    return self.emotes[name]
        return None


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
    minimum_bits: Minimum = None

    def _example(self) -> StandardEvent:
        amount = Amount(value=self.minimum_bits or 100, unit="bits")
        return StandardEvent(kind="cheer", amount=amount)

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "cheer" and _reaches(event, self.minimum_bits, "bits")

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, CheerTrigger) and _at_most(self.minimum_bits, other.minimum_bits)


class RaidTrigger(_SingleValueTrigger):
    type: Literal["raid"]
    minimum_viewers: Minimum = None

    def _example(self) -> StandardEvent:
        amount = Amount(value=self.minimum_viewers or 10, unit="viewers")
        return StandardEvent(kind="raid", amount=amount)

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "raid" and _reaches(event, self.minimum_viewers, "viewers")

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, RaidTrigger) and _at_most(
            self.minimum_viewers, other.minimum_viewers
        )


class DonationTrigger(_SingleValueTrigger):
    """A donation. Currencies aren't converted, so a minimum only counts for its own currency."""

    type: Literal["donation"]
    minimum_amount: Minimum = None
    currency: str | None = Field(default=None, min_length=1)
    """The currency's code, such as USD."""

    @model_validator(mode="after")
    def _check_currency(self) -> Self:
        if (self.minimum_amount is None) != (self.currency is None):
            raise ValueError("minimum_amount and currency need each other")
        return self

    def _example(self) -> StandardEvent:
        amount = Amount(value=self.minimum_amount or 5, unit=self.currency or "USD")
        return StandardEvent(kind="donation", amount=amount)

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "donation" and _reaches(event, self.minimum_amount, self.currency)

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, DonationTrigger) and (
            self.minimum_amount is None
            or (
                _same_name(other.currency, self.currency)
                and _at_most(self.minimum_amount, other.minimum_amount)
            )
        )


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


def _reaches(event: StandardEvent, minimum: float | None, unit: str | None) -> bool:
    """Whether the event's amount is at least the minimum, if there is one, in the same unit."""
    if minimum is None:
        return True
    amount = event.amount
    return amount is not None and _same_name(amount.unit, unit) and amount.value >= minimum


def _at_most(minimum: float | None, other: float | None) -> bool:
    """Whether every amount that reaches the other minimum also reaches this one."""
    return minimum is None or (other is not None and minimum <= other)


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
