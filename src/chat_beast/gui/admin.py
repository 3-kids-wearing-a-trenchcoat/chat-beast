"""The admin page: the live beast at the side, and tabs with everything else (ADR 0020)."""

from pathlib import Path
from typing import Protocol

from fastapi import FastAPI
from nicegui import ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.events import StandardEvent
from chat_beast.core.history import AcceptedEvent, History, ReceivedEvent
from chat_beast.gui.words import describe_action, describe_event

STYLE = Path(__file__).with_name("admin.css")
REFRESH_SECONDS = 0.25


class LiveBeast(Protocol):
    """The running beast, which `app.py` hands to the GUI."""

    @property
    def values(self) -> dict[str, str]: ...

    history: History

    def submit(self, event: StandardEvent, simulated: bool = False) -> bool: ...

    def back_to_default(self) -> None: ...


def add_admin(app: FastAPI, settings: BeastSettings, beast: LiveBeast) -> None:
    """Add the admin GUI to the web app, at `/admin`."""

    @ui.page("/")
    def admin() -> None:
        ui.add_css(STYLE)
        with ui.element("div").classes("admin"):
            with ui.element("aside"):
                _live_beast(beast)
            with ui.element("main"):
                with ui.tabs().props("align=left") as tabs:
                    live = ui.tab("Live")
                with ui.tab_panels(tabs, value=live), ui.tab_panel(live):
                    _simulate(settings, beast)
                    _received_events(beast)

    # The welcome message would announce NiceGUI's own address instead of ours.
    ui.run_with(
        app,
        mount_path="/admin",
        title="Chat Beast",
        dark=None,
        tailwind=False,
        show_welcome_message=False,
    )


def _live_beast(beast: LiveBeast) -> None:
    preview = ui.element("iframe").props('src="/beast?closeup" title="Live preview"')

    def show_whole_screen(whole: bool) -> None:
        preview.props(f'src="{"/beast" if whole else "/beast?closeup"}"')
        preview.classes(add="screen") if whole else preview.classes(remove="screen")

    ui.switch("Show the whole screen", on_change=lambda change: show_whole_screen(change.value))
    values = {trait: ui.label().classes("value") for trait in beast.values}

    def update() -> None:
        for trait, value in beast.values.items():
            values[trait].set_text(f"{trait.capitalize()}: {value}")

    ui.timer(REFRESH_SECONDS, update)
    ui.button("Back to default", on_click=beast.back_to_default).props("no-caps")
    ui.label("Clears all requests and overrides.").classes("hint")


def _simulate(settings: BeastSettings, beast: LiveBeast) -> None:
    def send(event: StandardEvent) -> None:
        if not beast.submit(event, simulated=True):
            ui.notify("Too many events are waiting. Try again in a moment.", type="warning")

    ui.label("Simulate").classes("heading")
    ui.label("Test events act on the real beast, so they also show on stream.").classes("warning")
    if not settings.triggers:
        ui.label("This beast has no triggers yet.").classes("hint")
    for number, trigger in enumerate(settings.triggers, start=1):
        with ui.element("div").classes("trigger"):
            ui.label(f"{number}.")
            for event in trigger.examples():
                action = trigger.match(event)
                assert action is not None, "an example must fire its trigger"
                with ui.element("div").classes("example"):
                    ui.button(
                        describe_event(event), on_click=lambda _, event=event: send(event)
                    ).props("outline no-caps")
                    ui.label(describe_action(action)).classes("hint")


def _received_events(beast: LiveBeast) -> None:
    ui.label("Recently received events").classes("heading")
    idle_chat = ui.switch("Show chat messages that fire no trigger")
    shown: tuple[int, bool] | None = None

    @ui.refreshable
    def events() -> None:
        newest = beast.history.newest(idle_chat.value)
        if not newest:
            ui.label("Nothing yet.").classes("hint")
        for received in newest:
            _received_event(received)

    def update() -> None:
        nonlocal shown
        current = (beast.history.count, idle_chat.value)
        if current != shown:
            shown = current
            events.refresh()

    with ui.element("div").classes("events"):
        events()
    ui.timer(REFRESH_SECONDS, update)


def _received_event(received: ReceivedEvent) -> None:
    with ui.element("div").classes("event"):
        ui.label(f"{received.time:%H:%M:%S}").classes("hint")
        with ui.element("div"):
            if not isinstance(received, AcceptedEvent):
                ui.label(received.received or "An empty event")
                ui.label(f"Rejected: {received.reason}").classes("rejected")
                return
            user = received.event.user
            by = f" by {user.name}" if user and user.name else ""
            test = "Test · " if received.simulated else ""
            ui.label(f"{test}{describe_event(received.event)}{by}")
            for fired in received.fired:
                ui.label(f"Trigger {fired.rank + 1}: {describe_action(fired.action)}")
            if not received.fired:
                ui.label("No trigger fired").classes("hint")
