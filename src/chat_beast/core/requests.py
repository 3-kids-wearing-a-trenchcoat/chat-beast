"""Requests: what chat asks of a trait."""

import dataclasses
from collections.abc import Mapping
from dataclasses import dataclass

from chat_beast.core.events import Requester


@dataclass(frozen=True)
class Request:
    """Asks for a trait to have a value, for a limited time."""

    value: str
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
        """Add a request in place of the requester's earlier one.

        Without a known requester, there's nothing to replace.
        """
        if request.requester is not None:
            self._entries = [
                entry for entry in self._entries if entry[1].requester != request.requester
            ]
        self.add(request, now)

    def clear(self) -> None:
        self._entries = []

    def change_values(self, new_names: Mapping[str, str]) -> None:
        """Rename the requested values, dropping requests for values without a new name."""
        self._entries = [
            (expires, dataclasses.replace(request, value=new_names[request.value]))
            for expires, request in self._entries
            if request.value in new_names
        ]

    def drop_expired(self, now: float) -> None:
        self._entries = [entry for entry in self._entries if now < entry[0]]

    def oldest_first(self) -> list[Request]:
        return [request for _, request in self._entries]
