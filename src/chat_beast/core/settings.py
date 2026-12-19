"""What all models for user settings have in common."""

from pydantic import BaseModel, ConfigDict


class Settings(BaseModel):
    """Part of a beast's definition. Unknown fields are errors, so that typos are noticed."""

    model_config = ConfigDict(extra="forbid", frozen=True)
