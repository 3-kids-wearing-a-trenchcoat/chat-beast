"""Triggers: rules that match standard events and send a request or an override to a trait.

To add a trigger type, write its class and add it to `TriggerSettings`.
"""

from typing import Annotated, ClassVar, Literal, Self

from pydantic import Field, model_validator

from chat_beast.core.events import StandardEvent
from chat_beast.core.overrides import Override
from chat_beast.core.requests import Priority, PrioritySetting, Request
from chat_beast.core.settings import Settings


class _Trigger(Settings):
    trait: str
    lasts_seconds: float = Field(gt=0, allow_inf_nan=False)
    action: Literal["request", "override"] = "request"
    priority: PrioritySetting = None
    """Only for requests. If it isn't set, they get the type's default."""
    default_priority: ClassVar[Priority] = Priority.HIGH

    @model_validator(mode="after")
    def _check_priority(self) -> Self:
        if self.action == "override" and self.priority is not None:
            raise ValueError(
                "an override has no priority: the order of the triggers decides which one wins"
            )
        return self

    def possible_values(self) -> set[str]:
        """Every value the trigger can ask for."""
        raise NotImplementedError

    def match(self, event: StandardEvent) -> Request | Override | None:
        """What the trigger does when this event arrives, or None if it doesn't fire."""
        value = self._wanted_value(event)
        if value is None:
            return None
        if self.action == "override":
            return Override(value, self.lasts_seconds)
        priority = self.priority or self.default_priority
        return Request(value, priority, self.lasts_seconds, event.requester)

    def _wanted_value(self, event: StandardEvent) -> str | None:
        """The value to ask for, or None if the event doesn't fire the trigger."""
        raise NotImplementedError


class EmotesTrigger(_Trigger):
    """Emotes in chat, each linked to a value. The last linked emote in a message counts."""

    type: Literal["emotes"]
    emotes: dict[str, str] = Field(min_length=1)
    """Emote names and the values they ask for."""
    default_priority: ClassVar[Priority] = Priority.LOW

    def possible_values(self) -> set[str]:
        return set(self.emotes.values())

    def _wanted_value(self, event: StandardEvent) -> str | None:
        if event.kind != "chat":
            return None
        # Not every bot lists the emotes, so fall back to the words in the message.
        for word in reversed(event.emotes or (event.text or "").split()):
            if word in self.emotes:
                return self.emotes[word]
        return None


class RedeemTrigger(_Trigger):
    """A channel point reward, matched by its name."""

    type: Literal["redeem"]
    reward: str = Field(min_length=1)
    value: str

    def possible_values(self) -> set[str]:
        return {self.value}

    def _wanted_value(self, event: StandardEvent) -> str | None:
        if event.kind != "redeem" or event.reward is None:
            return None
        if event.reward.strip().casefold() != self.reward.strip().casefold():
            return None
        return self.value


TriggerSettings = Annotated[EmotesTrigger | RedeemTrigger, Field(discriminator="type")]
"""Any type of trigger."""
