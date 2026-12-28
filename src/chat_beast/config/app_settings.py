"""The settings of the program itself, apart from the beast's (ADR 0049)."""

from pathlib import Path
from typing import Any

from pydantic import Field

from chat_beast.config.files import ConfigError, parse, read, validate, write
from chat_beast.core.editing import EditError
from chat_beast.core.settings import Settings

DEFAULT_PORT = 8420
SETTINGS_FILE = "settings.json"
VERSION = 1


class AppSettings(Settings):
    port: int = Field(default=DEFAULT_PORT, ge=1024, le=65535)
    old_port: int | None = None
    """The port that the addresses in OBS and the bot may still have. None once they're updated."""
    other_platforms: bool | None = None
    """Whether the streamer is also on platforms other than Twitch. None if they never said."""
    open_admin: bool = True
    """Whether starting the installed program opens the admin GUI."""


class AppSettingsStore:
    """The app settings, as they are now in their file."""

    def __init__(self, folder: Path) -> None:
        self._file = folder / SETTINGS_FILE
        self.settings = self._load()

    def change(self, **fields: Any) -> None:
        """Save new values for these fields, or raise an `EditError`."""
        settings = self.settings.model_copy(update=fields)
        try:
            write({"version": VERSION, **settings.model_dump(exclude_none=True)}, self._file)
        except OSError as error:
            raise EditError(f"It couldn't be saved: {error}") from error
        self.settings = settings

    def change_port(self, port: int) -> None:
        """Use another port from the next start on, and remember which one to replace."""
        if port != self.settings.port:
            old = self.settings.old_port or self.settings.port
            self.change(port=port, old_port=None if port == old else old)

    def _load(self) -> AppSettings:
        try:
            data = parse(read(self._file), str(self._file), VERSION)
            return validate(AppSettings, data, str(self._file))
        except FileNotFoundError:
            return AppSettings()
        except ConfigError as error:
            raise ConfigError(
                f"{error}\n\nIf you delete this file, Chat Beast starts with its usual settings."
            ) from error
