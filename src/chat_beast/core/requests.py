"""Requests: what chat asks of a trait."""

import dataclasses
from collections.abc import Mapping
from dataclasses import dataclass
from enum import IntEnum
from typing import Annotated

from pydantic import BeforeValidator, PlainSerializer

from chat_beast.core.events import Requester


class Priority(IntEnum):
    """Only the highest level with live requests counts (ADR 0014)."""

    LOW = 1
    HIGH = 2


def _priority_from_name(value: object) -> Priority | None:
    if value is None:
        return None
    for priority in Priority:
        if value is priority or value == priority.name.lower():
            return priority
    names = " or ".join(f'"{priority.name.lower()}"' for priority in Priority)
    raise ValueError(f"a priority must be {names}")


PrioritySetting = Annotated[
    Priority | None,
    BeforeValidator(_priority_from_name),
    PlainSerializer(lambda level: None if level is None else level.name.lower()),
]
"""A priority level, written as its name in the config. None if it isn't set."""


@dataclass(frozen=True)
class Request:
    """Asks for a trait to have a value, for a limited time."""

    value: str
    priority: Priority
    lifetime: float
    """In seconds."""
    requester: Requester | None = None
    brings_up_meter: bool = True
    """Whether it counts towards showing the vote meter."""


class LiveRequests:
    """Stores requests until they expire, so that decision modes don't each implement it."""

    def __init__(self) -> None:
        self._entries: list[tuple[float, Request]] = []
        """When each request expires, and the request, oldest request first."""

    def add(self, request: Request, now: float) -> None:
        self._entries.append((now + request.lifetime, request))

    def replace(self, request: Request, now: float) -> None:
        """Add a request in place of the requester's earlier one on the same priority level.

        Without a known requester, there's nothing to replace.
        """
        if request.requester is not None:
            self._entries = [
                (expires, other)
                for expires, other in self._entries
                if (other.requester, other.priority) != (request.requester, request.priority)
            ]
        self.add(request, now)

    def change_values(self, new_names: Mapping[str, str]) -> None:
        """Rename the requested values, dropping requests for values without a new name."""
        self._entries = [
            (expires, dataclasses.replace(request, value=new_names[request.value]))
            for expires, request in self._entries
            if request.value in new_names
        ]

    def drop_expired(self, now: float) -> None:
        self._entries = [entry for entry in self._entries if now < entry[0]]

    def highest_level(self) -> list[Request]:
        """The requests on the highest priority level that has any, oldest first."""
        highest = max((request.priority for _, request in self._entries), default=None)
        return [request for _, request in self._entries if request.priority == highest]
