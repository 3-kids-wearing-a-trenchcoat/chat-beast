"""What the parts of the admin GUI share."""

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Protocol
from urllib.parse import quote

from nicegui import ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import Edit
from chat_beast.core.events import EventKind, StandardEvent
from chat_beast.core.history import History
from chat_beast.core.rules import Command as BotCommand
from chat_beast.core.rules import Rule, RuleRun

REFRESH_SECONDS = 0.25
MOOD = "mood"
"""The one trait that can be edited so far."""
UNITS = {1: "seconds", 60: "minutes"}


class LiveBeast(Protocol):
    """The running beast, which `app.py` hands to the GUI."""

    @property
    def values(self) -> dict[str, str]: ...

    history: History

    def submit(self, event: StandardEvent, simulated: bool = False) -> bool: ...

    def back_to_default(self) -> None: ...


class Store(Protocol):
    """The beast's settings, which `app.py` hands to the GUI. Saving also changes the running
    beast. Failures raise an `EditError`."""

    settings: BeastSettings
    last_edit: Edit | None

    def save(self, edit: Edit, images: Mapping[str, bytes] | None = None) -> None: ...

    def undo(self) -> None: ...

    def name_for_image(self, original: str, content: bytes) -> str: ...


class EventCommand(Protocol):
    """One of the bot's events, which the streamer connects to the beast."""

    @property
    def label(self) -> str: ...

    @property
    def title(self) -> str: ...

    @property
    def group(self) -> str:
        """Where it is in the bot's list of events."""

    @property
    def command(self) -> str:
        """What the bot calls it."""

    @property
    def kind(self) -> EventKind: ...

    @property
    def file_name(self) -> str: ...


class MixItUp[Command: EventCommand](Protocol):
    """What the streamer imports into Mix It Up, and the commands it has, which `app.py` hands to
    the GUI."""

    last_received: dict[str, datetime]
    """By label, since the start."""

    def commands(self, generic: bool) -> Sequence[Command]: ...

    def in_both_versions(self) -> set[str]:
        """The labels of events that arrived in the Twitch and in the generic version."""

    def url(self, command: Command) -> str: ...

    def file(self, command: Command) -> bytes: ...

    async def check(self) -> None:
        """Raise a `CommandError` if its commands can't be run."""

    async def available_commands(self) -> list[BotCommand]:
        """The commands that rules can run, or a `CommandError`."""


class CommandRunner(Protocol):
    """Runs the commands of rules, which `app.py` hands to the GUI."""

    async def run(self, run: RuleRun) -> None: ...

    def problem(self, rule: Rule) -> str | None:
        """Why its command couldn't run the last time."""

    def latest_problem(self, rules: Sequence[Rule]) -> str | None:
        """Why the last command couldn't run, of any of these rules."""


class Backup(Protocol):
    """A beast that was replaced."""

    @property
    def time(self) -> datetime: ...


class OpenedPack(Protocol):
    """A beast that can be used instead of the current one. Its images can already be shown."""

    settings: BeastSettings


class Packs[B: Backup, P: OpenedPack](Protocol):
    """Beast packs and backups, which `app.py` hands to the GUI. Failures raise an `EditError`."""

    def backups(self) -> list[B]:
        """The newest first."""

    async def export(self, file: Path) -> None: ...

    async def open_import(self, file: Path, name: str) -> P:
        """Check a pack that can come from anyone, with the name the streamer knows it by."""

    async def open_backup(self, backup: B) -> P: ...

    async def open_new(self) -> P:
        """An empty beast, to start one from nothing."""

    async def use(self, pack: P) -> None:
        """Replace the beast with this one, after backing it up."""

    async def close(self, pack: P) -> None:
        """Forget a pack that isn't used."""


class AppSettings(Protocol):
    """The program's own settings (ADR 0049)."""

    @property
    def port(self) -> int:
        """The one it uses from the next start on."""

    @property
    def old_port(self) -> int | None:
        """The one that OBS and the bot may still have, until the streamer has updated them."""

    @property
    def other_platforms(self) -> bool | None:
        """None if the streamer never said."""

    @property
    def open_admin(self) -> bool: ...


class Program(Protocol):
    """The running program itself, which `app.py` hands to the GUI. Settings that can't be saved
    raise an `EditError`."""

    @property
    def version(self) -> str: ...

    @property
    def folder(self) -> Path:
        """Where everything is saved."""

    @property
    def port(self) -> int:
        """The one it uses now."""

    @property
    def installed(self) -> bool:
        """Whether it's the installed program, instead of running from source."""

    @property
    def settings(self) -> AppSettings: ...

    def change_port(self, port: int) -> None: ...

    def addresses_updated(self) -> None: ...

    def set_other_platforms(self, other: bool) -> None: ...

    def set_open_admin(self, opens: bool) -> None: ...

    def open_folder(self) -> None: ...

    def quit(self) -> None: ...


def unit_for(seconds: float) -> int:
    """The unit of time that shows a duration best, in seconds."""
    return 60 if seconds >= 60 and seconds % 60 == 0 else 1


def picture(image: str | None) -> ui.element:
    """One of the beast's images."""
    element = ui.element("img").classes("picture").props('alt=""')
    if image:
        element.props["src"] = f"/images/{quote(image)}"
    return element


def keep_fresh(state: Callable[[], object], build: Callable[[], None]) -> Callable[[], None]:
    """Build a part of the page, and build it again whenever the state it shows changes.

    Returns a function that checks for a change right away.
    """
    section = ui.refreshable(build)
    section()
    shown = state()

    def update() -> None:
        nonlocal shown
        current = state()
        if current != shown:
            shown = current
            section.refresh()

    ui.timer(REFRESH_SECONDS, update)
    return update
