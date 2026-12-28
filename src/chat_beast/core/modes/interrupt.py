"""The interrupt mode: the newest live request wins."""

from typing import Literal

from chat_beast.core.modes.base import DecisionMode, HoldingMode, HoldingSettings


class InterruptSettings(HoldingSettings):
    type: Literal["interrupt"]

    def create(self) -> DecisionMode:
        return InterruptMode(self)


class InterruptMode(HoldingMode):
    """The newest live request wins. When it expires, the previous one resumes if still live."""
