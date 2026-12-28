"""The standard event: the one format every bot's events arrive in (dev-docs/standard-events.md)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EventKind = Literal["chat", "redeem", "cheer", "sub", "raid", "follow", "donation", "custom"]

type Requester = tuple[str, str, str]
"""Identifies a chatter: the platform, "id" or "name", and that id or name."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class User(_Model):
    id: str | None = None
    name: str | None = None


class Amount(_Model):
    value: float = Field(allow_inf_nan=False)
    unit: str | None = None
    """Only missing if a donation came without its currency, as most do."""


class StandardEvent(_Model):
    kind: EventKind
    schema_version: Literal[1] = Field(default=1, alias="schema")
    platform: str | None = None
    user: User | None = None
    text: str | None = None
    emotes: tuple[str, ...] = ()
    amount: Amount | None = None
    reward: str | None = None
    name: str | None = None
    extras: dict[str, str] = Field(default_factory=dict)

    @property
    def requester(self) -> Requester | None:
        """Who sent the event, or None if that isn't known."""
        platform = self.platform or ""
        if self.user and self.user.id:
            return (platform, "id", self.user.id)
        if self.user and self.user.name:
            return (platform, "name", self.user.name.casefold())
        return None
