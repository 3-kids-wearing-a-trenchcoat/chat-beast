"""Decision modes: how a trait's live requests become its value (ADR 0010).

To add a mode, write a module with the mode and its settings, and add the settings to
`ModeSettings`.
"""

from chat_beast.core.modes.base import DecisionMode
from chat_beast.core.modes.instant import InstantSettings

ModeSettings = InstantSettings
"""The settings of any decision mode."""

__all__ = ["DecisionMode", "InstantSettings", "ModeSettings"]
