"""The "Backup & share" tab: exporting and importing beasts as packs, and restoring backups (ADRs
0050 to 0052)."""

import tempfile
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path

from nicegui import events, ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import EditError, image_of
from chat_beast.gui.parts import MOOD, Backup, OpenedPack, Packs, picture

EXTENSION = ".beastpack"
FILE_NAME = f"My beast{EXTENSION}"
MAX_MEGABYTES = 500


def share_tab[B: Backup, P: OpenedPack](packs: Packs[B, P]) -> None:
    _ShareTab(packs)


class _ShareTab[B: Backup, P: OpenedPack]:
    def __init__(self, packs: Packs[B, P]) -> None:
        self._packs = packs
        ui.label("Export").classes("heading")
        ui.label(
            "Save your beast as a beast pack: one file with its moods, images, triggers and all "
            "its other settings. Give it to someone else, or move it to another computer."
        )
        ui.label(
            "Whoever gets the file can see the names of your redeems and commands. It can't run "
            "anything in anyone's Mix It Up: each command has to be chosen again there."
        ).classes("hint")
        self._export_button = ui.button("Export my beast", on_click=self._export).props("no-caps")

        ui.label("Import").classes("heading")
        ui.label(
            "Use the beast in a beast pack. You see what's in it before it replaces your own "
            "beast, which is backed up first."
        )
        self._import()

        ui.label("Backups").classes("heading")
        ui.label(
            "Chat Beast makes one each time another beast replaces yours. Backups keep your choice "
            "of commands in Mix It Up."
        )
        self._list = ui.refreshable(self._backups)
        self._list()

        ui.label("New beast").classes("heading")
        ui.label(
            "Start from nothing: a beast with one mood, and no triggers or commands. Your current "
            "beast is backed up first."
        )
        self._new_button = ui.button("Start a new beast", on_click=self._start_new).props("no-caps")
        # Forms are kept apart from the list, so that they stay open when it's refreshed.
        self._forms = ui.element("div")

    async def _export(self) -> None:
        with _waiting(self._export_button):
            # The browser downloads it as a file, since images can make it large.
            folder = tempfile.TemporaryDirectory(prefix="chat-beast-", ignore_cleanup_errors=True)
            ui.context.client.on_delete(folder.cleanup)
            file = Path(folder.name) / FILE_NAME
            try:
                await self._packs.export(file)
            except EditError as error:
                ui.notify(str(error), type="negative")
            else:
                ui.download.file(file)

    def _import(self) -> None:
        upload = (
            ui.upload(
                on_upload=self._receive,
                on_rejected=self._reject,
                max_file_size=MAX_MEGABYTES * 1024 * 1024,
                auto_upload=True,
            )
            .props(f'accept="{EXTENSION}"')
            .classes("upload")
        )
        self._import_button = ui.button("Choose a beast pack").props("no-caps")
        self._import_button.on("click", js_handler=f"() => runMethod({upload.id}, 'pickFiles', [])")
        self._problem = ui.label().classes("rejected").props("role=status")

    def _reject(self) -> None:
        self._problem.set_text(f"Choose one beast pack of at most {MAX_MEGABYTES} MB.")

    async def _receive(self, upload: events.UploadEventArguments) -> None:
        upload.sender.run_method("reset")  # So that another one can be chosen.
        self._problem.set_text("")
        with tempfile.TemporaryDirectory(prefix="chat-beast-") as folder:
            file = Path(folder) / "pack"
            await upload.file.save(file)
            await self._open(
                self._import_button,
                self._problem.set_text,
                lambda: self._packs.open_import(file, upload.file.name),
                imported=True,
            )

    async def _start_new(self) -> None:
        await self._open(
            self._new_button,
            lambda problem: ui.notify(problem, type="negative"),
            self._packs.open_new,
            imported=False,
        )

    def _backups(self) -> None:
        backups = self._packs.backups()
        if not backups:
            ui.label("There are none yet.").classes("hint")
        with ui.element("div").classes("connections"):
            for backup in backups:
                self._backup(backup)

    def _backup(self, backup: B) -> None:
        name = f"{backup.time:%B} {backup.time.day}, {backup.time.year}, {backup.time:%H:%M:%S}"

        async def restore() -> None:
            await self._open(
                button,
                lambda problem: ui.notify(problem, type="negative"),
                lambda: self._packs.open_backup(backup),
                imported=False,
            )

        with ui.element("div").classes("connection"):
            ui.label(name)
            button = ui.button("Restore", on_click=restore).props("outline no-caps")
            button.props["aria-label"] = f"Restore the backup from {name}"

    async def _open(
        self,
        button: ui.button,
        report: Callable[[str], object],
        open_pack: Callable[[], Awaitable[P]],
        imported: bool,
    ) -> None:
        with _waiting(button):
            try:
                pack = await open_pack()
            except EditError as error:
                report(str(error))
                return
        if self._forms.is_deleted:  # The page was closed meanwhile.
            await self._packs.close(pack)
            return
        with self._forms:
            _ReplaceForm(self._packs, pack, imported, self._list.refresh)


class _ReplaceForm[B: Backup, P: OpenedPack]:
    """Shows what's in a pack, and asks whether to use it."""

    def __init__(
        self, packs: Packs[B, P], pack: P, imported: bool, replaced: Callable[[], object]
    ) -> None:
        self._packs = packs
        self._pack = pack
        self._replaced = replaced
        settings = pack.settings
        with ui.dialog().props("persistent") as self._dialog, ui.card().classes("form wide"):
            ui.label("Replace your beast with this one?").classes("heading")
            with ui.element("div").classes("cards small"):
                for mood in settings.traits[MOOD].values:
                    with ui.element("div"):
                        picture(image_of(settings, MOOD, mood))
                        ui.label(mood).classes("name")
            ui.label(_summary(settings))
            if imported and settings.rules:
                ui.label(
                    "Its commands do nothing until you choose one of your own for each, in the "
                    "Commands tab."
                ).classes("hint")
            ui.label(
                "This also shows on stream right away. The beast forgets what chat has asked for "
                "so far. Your current beast is backed up first."
            )
            self._problem = ui.label().classes("rejected")
            with ui.element("div").classes("buttons"):
                self._button = ui.button("Replace my beast", on_click=self._use).props(
                    "no-caps color=negative"
                )
                self._cancel = ui.button("Keep my current beast", on_click=self._dialog.close)
                self._cancel.props("no-caps flat")
        self._dialog.on("hide", self._close)
        ui.context.client.on_delete(self._forget)
        self._dialog.open()

    async def _use(self) -> None:
        self._cancel.disable()
        with _waiting(self._button):
            try:
                await self._packs.use(self._pack)
            except EditError as error:
                self._problem.set_text(str(error))
                self._cancel.enable()
                return
        self._dialog.close()
        self._replaced()
        ui.notify("Your beast was replaced. Undo brings the old one back.")

    async def _close(self) -> None:
        self._dialog.delete()
        await self._forget()

    async def _forget(self) -> None:
        await self._packs.close(self._pack)


class _waiting:
    """Shows that a button's work isn't done yet, and keeps it from being clicked again."""

    def __init__(self, button: ui.button) -> None:
        self._button = button

    def __enter__(self) -> None:
        self._button.props("loading")

    def __exit__(self, *_: object) -> None:
        if not self._button.is_deleted:
            self._button.props(remove="loading")


def _summary(settings: BeastSettings) -> str:
    trait = settings.traits[MOOD]
    moods, triggers = _count(trait.values, "mood"), _count(trait.triggers, "trigger")
    if trait.groups:
        triggers += f" in {_count(trait.groups, 'group')}"
    return f"It has {moods}, {triggers} and {_count(settings.rules, 'command')}."


def _count(items: Sequence[object], name: str) -> str:
    return f"{len(items) or 'no'} {name}{'' if len(items) == 1 else 's'}"
