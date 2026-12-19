"""Traits: the pieces of the beast's state that chat can influence, such as its mood."""

from typing import Self

from pydantic import Field, model_validator

from chat_beast.core.modes import ModeSettings
from chat_beast.core.requests import Request
from chat_beast.core.settings import Settings


class TraitSettings(Settings):
    values: tuple[str, ...] = Field(min_length=1)
    default: str
    mode: ModeSettings

    @model_validator(mode="after")
    def _check_values(self) -> Self:
        if len(set(self.values)) < len(self.values):
            raise ValueError("the same value is listed twice")
        if self.default not in self.values:
            raise ValueError(f'the default "{self.default}" isn\'t one of the values')
        return self


class Trait:
    """Wraps a decision mode: ignores invalid requests and falls back to the default value."""

    def __init__(self, settings: TraitSettings) -> None:
        self._settings = settings
        self._mode = settings.mode.create()

    def request(self, request: Request, now: float) -> None:
        if request.value in self._settings.values:
            self._mode.request(request, now)

    def tick(self, now: float) -> None:
        self._mode.tick(now)

    @property
    def value(self) -> str:
        value = self._mode.value()
        return self._settings.default if value is None else value
