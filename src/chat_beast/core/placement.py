"""Where the beast is on the screen, and how large it is (ADR 0022)."""

from pydantic import Field

from chat_beast.core.settings import Settings


class Placement(Settings):
    """Relative to the overlay's page, which covers the whole stream."""

    height_percent: float = Field(default=35, gt=0, le=100)
    """The beast's height. The width follows from its image."""
    x_percent: float = Field(default=100, ge=0, le=100)
    """From 0, at the left edge, to 100, at the right edge."""
    y_percent: float = Field(default=100, ge=0, le=100)
    """From 0, at the top edge, to 100, at the bottom edge."""
