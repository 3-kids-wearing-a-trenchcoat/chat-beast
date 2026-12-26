"""The Setup tab: adding the beast to OBS, connecting the stream bot (ADR 0033), and the program
itself."""

from collections.abc import Sequence
from datetime import datetime

from nicegui import ui

from chat_beast.core.rules import CommandError
from chat_beast.gui.parts import (
    REFRESH_SECONDS,
    EventCommand,
    MixItUp,
    Program,
    Store,
    keep_fresh,
)

DOWNLOADS = "https://github.com/3-kids-wearing-a-trenchcoat/chat-beast/releases"


def setup_tab[Command: EventCommand](
    store: Store, address: str, mix_it_up: MixItUp[Command], program: Program
) -> None:
    ui.label("OBS").classes("heading")
    _obs(f"{address}/beast")
    ui.label("Mix It Up").classes("heading")
    _MixItUpPart(store, mix_it_up)
    _Commands(mix_it_up)
    ui.label("Chat Beast").classes("heading")
    _program(program)


def _obs(url: str) -> None:
    ui.label("In OBS, add a Browser Source to your scene, and give it these properties:")
    with ui.element("div").classes("properties"):
        ui.label("URL")
        with ui.element("div").classes("buttons"):
            ui.label(url).classes("url")
            _copy_button("Copy", url)
        ui.label("Width, height")
        ui.label("The same as your stream, such as 1920 and 1080")
    ui.label("The Position tab sets where on your stream the beast stands, and its size.").classes(
        "hint"
    )


class _MixItUpPart[Command: EventCommand]:
    """The events to connect, those that the beast's triggers use first (ADR 0034)."""

    def __init__(self, store: Store, mix_it_up: MixItUp[Command]) -> None:
        self._store = store
        self._mix_it_up = mix_it_up
        self._statuses: dict[str, ui.label] = {}
        self._warnings: dict[str, ui.label] = {}

        ui.label("Connect each event you need, so that Mix It Up tells the beast when it happens:")
        with ui.element("ol").classes("steps"):
            for step in (
                "Download the event's file here.",
                "In Mix It Up, open Events and the event's group, and click Add Command next to "
                "the event.",
                "In the window that opens, click the last button at the bottom (Import Actions "
                "From File) and choose the file. Then click the save button.",
                "Click the play button next to the event, then Test Command. The event's line here "
                "shows when it arrived.",
            ):
                with ui.element("li"):
                    ui.label(step)

        events = ui.element("div")
        # Mix It Up's own Twitch events suit most streamers, so this stays in the background
        # (ADR 0035).
        self._generic = ui.switch(
            "I also stream on platforms other than Twitch", value=self._generic_arrived()
        ).classes("hint")
        ui.label(
            "The files for raids, follows and subs now use Mix It Up's generic events, which cover "
            "several platforms. If you connected the Twitch ones before, remove those commands in "
            "Mix It Up. Otherwise these events count twice."
        ).classes("warning").bind_visibility_from(self._generic, "value")
        with events:
            keep_fresh(lambda: (self._used_kinds(), self._generic.value), self._events)
        ui.timer(REFRESH_SECONDS, self._update)

    def _generic_arrived(self) -> bool:
        """Whether the streamer uses the generic events, as far as we know."""
        twitch = {command.label for command in self._mix_it_up.commands(generic=False)}
        return not self._mix_it_up.last_received.keys() <= twitch

    def _used_kinds(self) -> set[str]:
        """The kinds of events that fire the beast's triggers."""
        triggers = self._store.settings.triggers
        return {event.kind for trigger in triggers for event in trigger.examples()}

    def _events(self) -> None:
        self._statuses.clear()
        self._warnings.clear()
        used_kinds = self._used_kinds()
        commands = self._mix_it_up.commands(self._generic.value)
        used = [command for command in commands if command.kind in used_kinds]
        others = [command for command in commands if command.kind not in used_kinds]
        self._group("Your triggers need these", used)
        self._group("Other events" if used else "Events", others)
        self._update()

    def _group(self, name: str, commands: Sequence[Command]) -> None:
        if not commands:
            return
        ui.label(name).classes("subheading")
        with ui.element("div").classes("connections"):
            for command in commands:
                self._event(command)

    def _event(self, command: Command) -> None:
        with ui.element("div").classes("connection"):
            with ui.element("div"):
                ui.label(command.title)
                ui.label(f"In Mix It Up: {command.group} → {command.command}").classes("hint")
                self._statuses[command.label] = ui.label()
                self._warnings[command.label] = ui.label(
                    "The Twitch and the generic version of this event have both arrived. If both "
                    "are still set up in Mix It Up, remove one, or the event counts twice."
                ).classes("warning")
            with ui.element("div").classes("buttons"):
                ui.button(
                    "Download",
                    on_click=lambda: ui.download(self._mix_it_up.file(command), command.file_name),
                ).props("no-caps")
                _copy_button("Copy URL", self._mix_it_up.url(command))

    def _update(self) -> None:
        """Only change the texts: building the buttons again could swallow a click."""
        twice = self._mix_it_up.in_both_versions()
        for label, status in self._statuses.items():
            status.set_text(_received(self._mix_it_up.last_received.get(label)))
            self._warnings[label].set_visibility(label in twice)


class _Commands[Command: EventCommand]:
    """Whether the beast can run commands in Mix It Up (ADR 0042)."""

    def __init__(self, mix_it_up: MixItUp[Command]) -> None:
        self._mix_it_up = mix_it_up
        ui.label("Running commands").classes("subheading")
        ui.label(
            "Only needed for the Commands tab. In Mix It Up, open Services, then Developer API, "
            "and click Connect."
        )
        with ui.element("div").classes("connection"):
            self._status = ui.label("Not checked yet").props("role=status")
            self._button = ui.button("Check", on_click=self._check).props("outline no-caps")
        ui.timer(0, self._check, once=True)

    async def _check(self) -> None:
        self._button.disable()
        try:
            await self._mix_it_up.check()
        except CommandError as error:
            status = f"Not connected: {error}"
        else:
            status = "Connected: the beast can run commands in Mix It Up."
        if not self._status.is_deleted:
            self._status.set_text(status)
            self._button.enable()


def _program(program: Program) -> None:
    with ui.element("div").classes("properties"):
        ui.label("Version")
        with ui.element("div").classes("buttons"):
            ui.label(program.version)
            ui.link("All versions", DOWNLOADS, new_tab=True)
        ui.label("Saved in")
        with ui.element("div").classes("buttons"):
            ui.label(str(program.folder)).classes("url")
            ui.button("Open folder", on_click=program.open_folder).props("outline no-caps")
    ui.button("Quit Chat Beast", on_click=lambda: _ask_to_quit(program)).props("outline no-caps")


def _ask_to_quit(program: Program) -> None:
    def quit_program() -> None:
        card.clear()
        with card:
            ui.label("Chat Beast has stopped").classes("heading")
            ui.label("You can close this page.")
            ui.add_css("#popup { display: none !important }")  # "Connection lost"
            ui.timer(0.5, program.quit, once=True)  # The page has to get this message first.

    with ui.dialog().props("persistent") as dialog, ui.card().classes("form") as card:
        ui.label("Quit Chat Beast?").classes("heading")
        ui.label(
            "The beast stops reacting to your stream. OBS keeps showing its last picture until you "
            "hide it there or start Chat Beast again."
        )
        with ui.element("div").classes("buttons"):
            ui.button("Quit", on_click=quit_program).props("no-caps color=negative")
            ui.button("Keep it running", on_click=dialog.close).props("no-caps flat")
    dialog.on("hide", dialog.delete)
    dialog.open()


def _received(time: datetime | None) -> str:
    if time is None:
        return "Nothing received since the beast was started"
    day = "" if time.date() == datetime.now().date() else f"{time:%B} {time.day}, "
    return f"Last received: {day}{time:%H:%M:%S}"


def _copy_button(text: str, copied: str) -> None:
    def copy() -> None:
        ui.clipboard.write(copied)
        ui.notify("Copied")

    ui.button(text, on_click=copy).props("outline no-caps")
