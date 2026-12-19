"""Triggers: rules that match standard events and send requests to a trait.

To add a trigger type, write its class and add it to `TriggerSettings`.
"""

from typing import Annotated, Literal

from pydantic import Field

from chat_beast.core.events import StandardEvent
from chat_beast.core.requests import Priority, PrioritySetting, Request
from chat_beast.core.settings import Settings


class _Trigger(Settings):
    trait: str
    lasts_seconds: float = Field(gt=0, allow_inf_nan=False)
    priority: PrioritySetting = Priority.HIGH

    def _request(self, value: str, event: StandardEvent) -> Request:
        return Request(value, self.priority, self.lasts_seconds, event.requester)


class EmotesTrigger(_Trigger):
    """Emotes in chat, each linked to a value. The last linked emote in a message counts."""

    type: Literal["emotes"]
    emotes: dict[str, str] = Field(min_length=1)
    """Emote names and the values they ask for."""
    priority: PrioritySetting = Priority.LOW

    def possible_values(self) -> set[str]:
        return set(self.emotes.values())

    def match(self, event: StandardEvent) -> Request | None:
        if event.kind != "chat":
            return None
        # Not every bot lists the emotes, so fall back to the words in the message.
        for word in reversed(event.emotes or (event.text or "").split()):
            if word in self.emotes:
                return self._request(self.emotes[word], event)
        return None


class RedeemTrigger(_Trigger):
    """A channel point reward, matched by its name."""

    type: Literal["redeem"]
    reward: str = Field(min_length=1)
    value: str

    def possible_values(self) -> set[str]:
        return {self.value}

    def match(self, event: StandardEvent) -> Request | None:
        if event.kind != "redeem" or event.reward is None:
            return None
        if event.reward.strip().casefold() != self.reward.strip().casefold():
            return None
        return self._request(self.value, event)


TriggerSettings = Annotated[EmotesTrigger | RedeemTrigger, Field(discriminator="type")]
"""Any type of trigger."""
