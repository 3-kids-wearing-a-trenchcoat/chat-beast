"""The replace mode: a new request takes the place of the one before."""

from typing import Literal

from chat_beast.core.modes.base import DecisionMode, HoldingMode, HoldingSettings
from chat_beast.core.requests import Request


class ReplaceSettings(HoldingSettings):
    type: Literal["replace"]

    def create(self) -> DecisionMode:
        return ReplaceMode(self)


class ReplaceMode(HoldingMode):
    """The newest request wins, and any earlier one is lost."""

    def _add(self, request: Request, now: float) -> None:
        self._requests.clear()
        self._requests.add(request, now)
