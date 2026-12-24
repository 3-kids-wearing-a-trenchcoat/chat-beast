"""The Decision mode tab: how chat's requests decide the mood (ADR 0028), and when the vote meter
shows (ADR 0029)."""

from nicegui import ui

from chat_beast.core.editing import EditError, change_mode
from chat_beast.core.meter import MeterSettings
from chat_beast.core.modes import InstantSettings, ModeSettings, VoteSettings
from chat_beast.gui.parts import MOOD, REFRESH_SECONDS, Store

MODES = {
    "instant": "Instant: the newest request wins at once",
    "vote": "Vote: the mood with the most votes wins",
}
METER = {"never": "Never", "votes": "When there are votes", "always": "Always"}


def decision_tab(store: Store) -> None:
    _DecisionForm(store)


class _DecisionForm:
    def __init__(self, store: Store) -> None:
        self._store = store
        self._shown = self._current, self._current_meter

        ui.label("How chat decides the mood").classes("heading")
        with ui.element("div").classes("settings"):
            self._type = ui.radio(MODES)
            ui.label("Each chatter has one vote on each priority level.").classes(
                "hint"
            ).bind_visibility_from(self._type, "value", value="vote")
            self._minimum = ui.number("Keep each mood for at least", min=0, suffix="seconds")
            self._margin = ui.number("Lead needed to replace the current mood", min=0, suffix="%")
            self._margin.bind_visibility_from(self._type, "value", value="vote")
            with ui.element("div") as meter:
                ui.label("Show the vote meter on stream").classes("subheading")
                self._show_meter = ui.radio(METER)
                self._votes = ui.number("Votes it takes to appear", min=1, precision=0)
                self._votes.bind_visibility_from(self._show_meter, "value", value="votes")
                ui.label(
                    "In each trigger, you can choose whether its votes make the meter appear. "
                    "The Position tab sets where it stands."
                ).classes("hint")
            meter.bind_visibility_from(self._type, "value", value="vote")
            self._problem = ui.label().classes("rejected")
            with ui.element("div").classes("buttons"):
                self._save_button = ui.button("Save", on_click=self._save).props("no-caps")
                self._cancel_button = ui.button("Cancel", on_click=self._show).props("no-caps flat")
        self._show()
        fields = (self._type, self._minimum, self._margin, self._show_meter, self._votes)
        for field in fields:
            field.on_value_change(self._update_buttons)
        self._update_buttons()
        ui.timer(REFRESH_SECONDS, self._follow)

    @property
    def _current(self) -> ModeSettings:
        return self._store.settings.traits[MOOD].mode

    @property
    def _current_meter(self) -> MeterSettings:
        return self._store.settings.traits[MOOD].meter

    def _show(self) -> None:
        """Show the saved settings, or the usual ones for what the current mode doesn't have."""
        self._shown = mode, meter = self._current, self._current_meter
        margin = mode if isinstance(mode, VoteSettings) else VoteSettings(type="vote")
        self._type.set_value(mode.type)
        self._minimum.set_value(mode.minimum_seconds)
        self._margin.set_value(margin.margin_percent)
        self._show_meter.set_value(meter.show)
        self._votes.set_value(meter.minimum_votes)
        self._problem.set_text("")

    def _follow(self) -> None:
        """Show changes from elsewhere, such as Undo. Other edits leave the fields alone."""
        if (self._current, self._current_meter) != self._shown:
            self._show()

    def _update_buttons(self) -> None:
        try:
            changed = self._entered() != (self._current, self._current_meter)
        except EditError:
            changed = True
        self._save_button.set_enabled(changed)
        self._cancel_button.set_enabled(changed)

    def _entered(self) -> tuple[ModeSettings, MeterSettings]:
        minimum = _number(self._minimum, "how long each mood is kept")
        if self._type.value == "instant":
            return InstantSettings(type="instant", minimum_seconds=minimum), self._current_meter
        margin = _number(self._margin, "the lead")
        mode = VoteSettings(type="vote", minimum_seconds=minimum, margin_percent=margin)
        return mode, self._entered_meter()

    def _entered_meter(self) -> MeterSettings:
        changed = {"show": self._show_meter.value}
        if self._show_meter.value == "votes":
            if not self._votes.value or self._votes.value < 1:
                raise EditError("Give how many votes it takes for the meter to appear, 1 or more.")
            changed["minimum_votes"] = int(self._votes.value)
        return self._current_meter.model_copy(update=changed)

    def _save(self) -> None:
        try:
            mode, meter = self._entered()
        except EditError as error:
            self._problem.set_text(str(error))
            return
        if mode.type == self._current.type:
            self._save_now(mode, meter)
        else:
            self._ask_to_switch(mode, meter)

    def _save_now(self, mode: ModeSettings, meter: MeterSettings) -> None:
        try:
            self._store.save(change_mode(self._store.settings, MOOD, mode, meter))
        except EditError as error:
            self._problem.set_text(str(error))
        else:
            self._show()
            self._update_buttons()

    def _ask_to_switch(self, mode: ModeSettings, meter: MeterSettings) -> None:
        def switch() -> None:
            dialog.close()
            self._save_now(mode, meter)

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
