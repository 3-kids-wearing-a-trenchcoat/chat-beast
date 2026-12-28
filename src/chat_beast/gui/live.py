"""The Live tab: simulating events, and the ones recently received."""

from nicegui import ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.events import StandardEvent
from chat_beast.core.history import AcceptedEvent, ReceivedEvent
from chat_beast.gui.parts import LiveBeast, Store, keep_fresh
from chat_beast.gui.words import describe_event, describe_request


def live_tab(store: Store, beast: LiveBeast) -> None:
    keep_fresh(lambda: store.settings, lambda: _simulate(store.settings, beast))
    ui.label("Recently received events").classes("heading")
    idle_chat = ui.switch("Show chat messages that fire no trigger")
    with ui.element("div").classes("events"):
        keep_fresh(
            lambda: (beast.history.count, idle_chat.value),
            lambda: _received_events(beast, idle_chat.value),
        )


def _simulate(settings: BeastSettings, beast: LiveBeast) -> None:
    def send(event: StandardEvent) -> None:
        if not beast.submit(event, simulated=True):
            ui.notify("Too many events are waiting. Try again in a moment.", type="warning")

    ui.label("Simulate").classes("heading")
    ui.label("Test events act on the real beast, so they also show on stream.").classes("warning")
    groups = [group for trait in settings.traits.values() for group in trait.groups]
    if not any(group.triggers for group in groups):
        ui.label("This beast has no triggers yet.").classes("hint")
    for group in groups:
        if group.triggers:
            ui.label(group.name).classes("subheading")
        for trigger in group.triggers:
            with ui.element("div").classes("trigger"):
                for event in trigger.examples():
                    request = trigger.match(event)
                    assert request is not None, "an example must fire its trigger"
                    with ui.element("div").classes("example"):
                        ui.button(
                            describe_event(event), on_click=lambda _, event=event: send(event)
                        ).props("outline no-caps")
                        ui.label(describe_request(request)).classes("hint")


def _received_events(beast: LiveBeast, idle_chat: bool) -> None:
    newest = beast.history.newest(idle_chat)
    if not newest:
        ui.label("Nothing yet.").classes("hint")
    for received in newest:
        _received_event(received)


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
                ui.label(f"{fired.group}: {describe_request(fired.request)}")
            if not received.fired:
                ui.label("No trigger fired").classes("hint")
