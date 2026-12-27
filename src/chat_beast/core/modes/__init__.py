"""Decision modes: how the live requests of a group of triggers become its value (ADR 0010).

To add a mode, write a module with the mode and its settings, and add the settings to
`ModeSettings`.
"""

from typing import Annotated

from pydantic import Field

from chat_beast.core.modes.base import DecisionMode, Tally
from chat_beast.core.modes.interrupt import InterruptSettings
from chat_beast.core.modes.replace import ReplaceSettings
from chat_beast.core.modes.turns import TurnsSettings
from chat_beast.core.modes.vote import MeterSettings, VoteSettings

ModeSettings = Annotated[
    TurnsSettings | ReplaceSettings | InterruptSettings | VoteSettings, Field(discriminator="type")
]
"""The settings of any decision mode."""

__all__ = [
    "DecisionMode",
    "InterruptSettings",
    "MeterSettings",
    "ModeSettings",
    "ReplaceSettings",
    "Tally",
    "TurnsSettings",
    "VoteSettings",
]
