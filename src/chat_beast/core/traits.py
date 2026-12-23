"""Traits: the pieces of the beast's state that chat can influence, such as its mood."""

from collections.abc import Mapping
from typing import Self

from pydantic import Field, model_validator

from chat_beast.core.modes import ModeSettings
from chat_beast.core.overrides import LiveOverrides, Override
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
    """Wraps a decision mode: ignores invalid requests, applies overrides and falls back to the
    default value.

    The mode keeps running during an override, so requests made meanwhile count when it ends.
    """

    def __init__(self, settings: TraitSettings) -> None:
        self._settings = settings
        self._mode = settings.mode.create()
        self._overrides = LiveOverrides()

    def request(self, request: Request, now: float) -> None:
        if request.value in self._settings.values:
            self._mode.request(request, now)

    def override(self, override: Override, rank: int, now: float) -> None:
        self._overrides.set(override, rank, now)

    def change(
        self, settings: TraitSettings, new_names: Mapping[str, str], new_ranks: Mapping[int, int]
    ) -> None:
        """Take on edited settings, keeping requests and overrides for values that still exist."""
        if settings.mode.type == self._settings.mode.type:
            self._mode.change_values(new_names)
            self._mode.change_settings(settings.mode)
        else:
            self._mode = settings.mode.create()
        self._overrides.change(new_names, new_ranks)
        self._settings = settings

    def reset(self) -> None:
        """Drop all requests and overrides, so the trait returns to its default value."""
        self._mode = self._settings.mode.create()
        self._overrides = LiveOverrides()

    def tick(self, now: float) -> None:
        self._mode.tick(now)
        self._overrides.drop_expired(now)

    @property
    def value(self) -> str:
        for value in (self._overrides.value(), self._mode.value()):
            if value is not None:
                return value
        return self._settings.default
