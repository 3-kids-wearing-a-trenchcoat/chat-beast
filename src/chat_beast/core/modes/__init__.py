"""Decision modes: how a trait's live requests become its value (ADR 0010).

To add a mode, write a module with the mode and its settings, and add the settings to
`ModeSettings`.
"""

from typing import Annotated

from pydantic import Field

from chat_beast.core.modes.base import DecisionMode, Tally
from chat_beast.core.modes.instant import InstantSettings
from chat_beast.core.modes.vote import VoteSettings

ModeSettings = Annotated[InstantSettings | VoteSettings, Field(discriminator="type")]
"""The settings of any decision mode."""

__all__ = ["DecisionMode", "InstantSettings", "ModeSettings", "Tally", "VoteSettings"]
