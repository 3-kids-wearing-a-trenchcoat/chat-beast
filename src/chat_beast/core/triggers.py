"""Triggers: they match standard events and send a request to the trait they belong to.

To add a trigger type, write its class and add it to `TriggerSettings`.
"""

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
    """Emotes in chat, each linked to a value. The last linked emote in a message counts, whether
    or not the bot recognized it as an emote."""

    type: Literal["emotes"]
    emotes: dict[str, str] = Field(min_length=1)
    """Emote names and the values they ask for."""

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
    """A donation. Currencies aren't converted, so limits only count for their own currency."""

    type: Literal["donation"]
    minimum_amount: Limit = None
    maximum_amount: Limit = None
    currency: str | None = Field(default=None, min_length=1)
    """The currency's code, such as USD."""

    @model_validator(mode="after")
    def _check_limits(self) -> Self:
        if self._limits.any == (self.currency is None):
            raise ValueError("a minimum or maximum amount and a currency need each other")
        self._limits.check()
        return self

    @property
    def _limits(self) -> "_Limits":
        return _Limits(self.minimum_amount, self.maximum_amount, self.currency)

    def _example(self) -> StandardEvent:
        amount = self._limits.example(5)
        return StandardEvent(
            kind="donation", amount=amount.model_copy(update={"unit": self.currency or "USD"})
        )

    def _matches(self, event: StandardEvent) -> bool:
        return event.kind == "donation" and self._limits.match(event)

    def includes(self, other: "TriggerSettings") -> bool:
        return isinstance(other, DonationTrigger) and self._limits.include(other._limits)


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
    unit: str | None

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
        """Whether every amount within the other limits is also within these."""
        if not self.any:
            return True
        return (
            _same_name(self.unit, other.unit)
            and (
                self.minimum is None
                or (other.minimum is not None and self.minimum <= other.minimum)
            )
            and (
                self.maximum is None
                or (other.maximum is not None and self.maximum >= other.maximum)
            )
        )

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
