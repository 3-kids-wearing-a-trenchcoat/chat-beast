"""What the parts of the admin GUI share."""

from collections.abc import Callable, Mapping
from typing import Protocol

from nicegui import ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import Edit
from chat_beast.core.events import StandardEvent
from chat_beast.core.history import History

REFRESH_SECONDS = 0.25
MOOD = "mood"
"""The one trait that can be edited so far."""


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
