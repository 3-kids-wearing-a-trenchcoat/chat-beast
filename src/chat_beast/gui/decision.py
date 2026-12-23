"""The Decision mode tab: how chat's requests decide the mood (ADR 0028)."""

from nicegui import ui

from chat_beast.core.editing import EditError, change_mode
from chat_beast.core.modes import InstantSettings, ModeSettings, VoteSettings
from chat_beast.gui.parts import MOOD, REFRESH_SECONDS, Store

MODES = {
    "instant": "Instant: the newest request wins at once",
    "vote": "Vote: the mood with the most votes wins",
}


def decision_tab(store: Store) -> None:
    _DecisionForm(store)


class _DecisionForm:
    def __init__(self, store: Store) -> None:
        self._store = store
        self._shown = self._current

        ui.label("How chat decides the mood").classes("heading")
        with ui.element("div").classes("settings"):
            self._type = ui.radio(MODES)
            ui.label("Each chatter has one vote on each priority level.").classes(
                "hint"
            ).bind_visibility_from(self._type, "value", value="vote")
            self._minimum = ui.number("Keep each mood for at least", min=0, suffix="seconds")
            self._margin = ui.number("Lead needed to replace the current mood", min=0, suffix="%")
            self._margin.bind_visibility_from(self._type, "value", value="vote")
            self._problem = ui.label().classes("rejected")
            with ui.element("div").classes("buttons"):
                self._save_button = ui.button("Save", on_click=self._save).props("no-caps")
                self._cancel_button = ui.button("Cancel", on_click=self._show).props("no-caps flat")
        self._show()
        for field in (self._type, self._minimum, self._margin):
            field.on_value_change(self._update_buttons)
        self._update_buttons()
        ui.timer(REFRESH_SECONDS, self._follow)

    @property
    def _current(self) -> ModeSettings:
        return self._store.settings.traits[MOOD].mode

    def _show(self) -> None:
        """Show the saved settings, or the usual ones for what the current mode doesn't have."""
        mode = self._shown = self._current
        margin = mode if isinstance(mode, VoteSettings) else VoteSettings(type="vote")
        self._type.set_value(mode.type)
        self._minimum.set_value(mode.minimum_seconds)
        self._margin.set_value(margin.margin_percent)
        self._problem.set_text("")

    def _follow(self) -> None:
        """Show changes from elsewhere, such as Undo. Other edits leave the fields alone."""
        if self._current != self._shown:
            self._show()

    def _update_buttons(self) -> None:
        try:
            changed = self._entered() != self._current
        except EditError:
            changed = True
        self._save_button.set_enabled(changed)
        self._cancel_button.set_enabled(changed)

    def _entered(self) -> ModeSettings:
        minimum = _number(self._minimum, "how long each mood is kept")
        if self._type.value == "instant":
            return InstantSettings(type="instant", minimum_seconds=minimum)
        margin = _number(self._margin, "the lead")
        return VoteSettings(type="vote", minimum_seconds=minimum, margin_percent=margin)

    def _save(self) -> None:
        try:
            mode = self._entered()
        except EditError as error:
            self._problem.set_text(str(error))
            return
        if mode.type == self._current.type:
            self._save_now(mode)
        else:
            self._ask_to_switch(mode)

    def _save_now(self, mode: ModeSettings) -> None:
        try:
            self._store.save(change_mode(self._store.settings, MOOD, mode))
        except EditError as error:
            self._problem.set_text(str(error))
        else:
            self._show()
            self._update_buttons()

    def _ask_to_switch(self, mode: ModeSettings) -> None:
        def switch() -> None:
            dialog.close()
            self._save_now(mode)

        with ui.dialog().props("persistent") as dialog, ui.card().classes("form"):
            ui.label(f"Switch to the {mode.type} mode?").classes("heading")
            ui.label(
                "The beast forgets everything chat has asked for so far, including redeems that "
                "are still active. Undo can't bring that back."
            )
            ui.label("Overrides keep running.").classes("hint")
            with ui.element("div").classes("buttons"):
                ui.button(f"Switch to {mode.type}", on_click=switch).props("no-caps color=negative")
                ui.button("Keep the current mode", on_click=dialog.close).props("no-caps flat")
        dialog.on("hide", dialog.delete)
        dialog.open()


def _number(field: ui.number, what: str) -> float:
    if field.value is None or field.value < 0:
        raise EditError(f"Give {what}, 0 or more.")
    return float(field.value)
