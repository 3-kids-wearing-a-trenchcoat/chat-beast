"""The admin page: the live beast at the side, and tabs with everything else (ADR 0020)."""

from collections.abc import Callable
from pathlib import Path

from fastapi import FastAPI
from nicegui import ui

from chat_beast.core.editing import EditError
from chat_beast.gui.commands import commands_tab
from chat_beast.gui.decision import decision_tab
from chat_beast.gui.live import live_tab
from chat_beast.gui.moods import moods_tab
from chat_beast.gui.parts import (
    MOOD,
    REFRESH_SECONDS,
    Backup,
    CommandRunner,
    EventCommand,
    LiveBeast,
    MixItUp,
    OpenedPack,
    Packs,
    Program,
    Store,
    keep_fresh,
)
from chat_beast.gui.position import position_tab
from chat_beast.gui.setup import setup_tab
from chat_beast.gui.share import share_tab
from chat_beast.gui.triggers import triggers_tab

STYLE = Path(__file__).with_name("admin.css")
ICON = Path(__file__).parents[1] / "icon.ico"


def add_admin[Command: EventCommand, B: Backup, P: OpenedPack](
    app: FastAPI,
    store: Store,
    beast: LiveBeast,
    address: str,
    mix_it_up: MixItUp[Command],
    commands: CommandRunner,
    packs: Packs[B, P],
    program: Program,
) -> None:
    """Add the admin GUI to the web app, at `/admin`. The address is the web app's own."""

    @ui.page("/")
    def admin(tab: str = "Live") -> None:
        ui.add_css(STYLE)
        with ui.element("div").classes("admin"):
            with ui.element("aside"):
                _live_beast(store, beast, commands)
            with ui.element("main"):
                _tabs(
                    store,
                    beast,
                    lambda: commands_tab(store, mix_it_up, commands),
                    lambda: share_tab(packs),
                    lambda: setup_tab(store, address, mix_it_up, program),
                    tab,
                )

    # The welcome message would announce NiceGUI's own address instead of ours.
    ui.run_with(
        app,
        mount_path="/admin",
        title="Chat Beast",
        favicon=ICON,
        dark=None,
        tailwind=False,
        show_welcome_message=False,
    )


def _tabs(
    store: Store,
    beast: LiveBeast,
    commands: Callable[[], None],
    share: Callable[[], None],
    setup: Callable[[], None],
    first: str,
) -> None:
    """The tabs, with this one open if it exists."""
    contents: dict[str, Callable[[], None]] = {"Live": lambda: live_tab(store, beast)}
    if MOOD in store.settings.traits:
        contents["Moods"] = lambda: moods_tab(store)
        contents["Triggers"] = lambda: triggers_tab(store)
        contents["Commands"] = commands
        contents["Decision mode"] = lambda: decision_tab(store)
    contents["Position"] = lambda: position_tab(store)
    contents["Backup & share"] = share
    contents["Setup"] = setup
    with ui.tabs().props("align=left no-caps") as tabs:
        for name in contents:
            ui.tab(name)
    with ui.tab_panels(tabs, value=first if first in contents else "Live", animated=False):
        for name, content in contents.items():
            with ui.tab_panel(name):
                content()


def _values(beast: LiveBeast) -> None:
    for trait, value in beast.values.items():
        ui.label(f"{trait.capitalize()}: {value}").classes("value")


def _live_beast(store: Store, beast: LiveBeast, commands: CommandRunner) -> None:
    preview = ui.element("iframe").props('src="/beast?closeup" title="Live preview"')

    def show_whole_screen(whole: bool) -> None:
        preview.props(f'src="{"/beast" if whole else "/beast?closeup"}"')
        preview.classes(add="screen") if whole else preview.classes(remove="screen")

    def undo() -> None:
        try:
            store.undo()
        except EditError as error:
            ui.notify(str(error), type="negative")

    ui.switch("Show the whole screen", on_change=lambda change: show_whole_screen(change.value))
    keep_fresh(lambda: beast.values, lambda: _values(beast))
    with ui.element("div").classes("buttons"):
        ui.button("Back to default", on_click=beast.back_to_default).props("no-caps").tooltip(
            "Clears all requests and overrides"
        )
        undo_button = ui.button("Undo", on_click=undo).props("no-caps outline")
    last_edit = ui.label().classes("hint")
    problem_label = ui.label().classes("warning").props("role=status")

    def update() -> None:
        undo_button.set_enabled(store.last_edit is not None)
        last_edit.set_text(
            f"Last change: {store.last_edit.description}" if store.last_edit else "Nothing to undo"
        )
        problem = commands.latest_problem(store.settings.rules)
        problem_label.set_text(f"A command didn't run: {problem}" if problem else "")
        problem_label.set_visibility(problem is not None)

    ui.timer(REFRESH_SECONDS, update)
