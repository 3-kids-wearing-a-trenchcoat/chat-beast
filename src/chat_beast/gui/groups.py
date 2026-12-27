"""The form for a group of triggers: its name, and how it decides between them (ADRs 0054 and
0055)."""

from collections.abc import Callable

from nicegui import ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import (
    MAX_NAME_LENGTH,
    Edit,
    EditError,
    add_group,
    change_group,
    delete_group,
)
from chat_beast.core.groups import GroupSettings
from chat_beast.core.modes import (
    InterruptSettings,
    MeterSettings,
    ModeSettings,
    ReplaceSettings,
    TurnsSettings,
    VoteSettings,
)
from chat_beast.gui.parts import MOOD, Store

MODES = {
    "interrupt": (
        "Interrupt",
        "a new one shows at once, and then the earlier one again if it has time left",
    ),
    "replace": ("Replace", "a new one shows at once, and the earlier one is lost"),
    "turns": ("Take turns", "a new one waits until the earlier ones are done"),
    "vote": ("Vote", "the mood with the most votes shows, and each chatter has one vote"),
}
"""What the decision modes are called, and what each one does."""
METER = {"never": "Never", "votes": "When there are votes", "always": "Always"}


def describe_mode(mode: ModeSettings) -> str:
    """E.g. "Take turns: a new one waits until the earlier ones are done."."""
    name, explanation = MODES[mode.type]
    return f"{name}: {explanation}."


class GroupForm:
    """The form for one group, or for a new one."""

    def __init__(self, store: Store, group: GroupSettings | None) -> None:
        self._store = store
        self._group = group
        mode = group.mode if group else InterruptSettings(type="interrupt")
        self._saved_mode = mode
        vote = mode if isinstance(mode, VoteSettings) else VoteSettings(type="vote")

        with ui.dialog().props("persistent") as self._dialog, ui.card().classes("form wide"):
            ui.label("Change group" if group else "Add a group").classes("heading")
            self._name = ui.input("Name", value=group.name if group else "")
            self._name.props(f"maxlength={MAX_NAME_LENGTH}")
            ui.label("When something new arrives while another one is active").classes("subheading")
            self._mode = ui.radio(
                {name: f"{title}: {explanation}" for name, (title, explanation) in MODES.items()},
                value=mode.type,
                on_change=self._use_mode,
            ).classes("choices")
            self._minimum = ui.number("Keep each mood for at least", min=0, suffix="seconds")
            self._minimum.bind_visibility_from(self._mode, "value", lambda name: name != "turns")
            with ui.element("div").classes("settings") as votes:
                self._margin = ui.number(
                    "Lead needed to replace the current mood",
                    value=vote.margin_percent,
                    min=0,
                    suffix="%",
                )
                ui.label("Show the vote meter on stream").classes("subheading")
                self._show_meter = ui.radio(METER, value=vote.meter.show)
                self._votes = ui.number(
                    "Votes it takes to appear", value=vote.meter.minimum_votes, min=1, precision=0
                )
                self._votes.bind_visibility_from(self._show_meter, "value", value="votes")
                ui.label(
                    "The meter hides while a higher group shows. The Position tab sets where it "
                    "stands."
                ).classes("hint")
            votes.bind_visibility_from(self._mode, "value", value="vote")
            self._use_mode()
            self._problem = ui.label().classes("rejected")
            with ui.element("div").classes("buttons"):
                ui.button("Save", on_click=self._save).props("no-caps")
                ui.button("Cancel", on_click=self._dialog.close).props("no-caps flat")
                if group:
                    ui.button("Delete", on_click=self._delete).props("no-caps flat color=negative")
        self._dialog.on("hide", self._dialog.delete)
        self._dialog.open()

    def _use_mode(self) -> None:
        """Show the shortest time that's saved for the chosen mode, or its usual one."""
        saved = self._saved_mode
        if self._mode.value == saved.type and not isinstance(saved, TurnsSettings):
            self._minimum.set_value(saved.minimum_seconds)
        else:
            usual = VoteSettings(type="vote").minimum_seconds if self._mode.value == "vote" else 0
            self._minimum.set_value(usual)

    def _entered_mode(self) -> ModeSettings:
        if self._mode.value == "turns":
            return TurnsSettings(type="turns")
        minimum = _number(self._minimum, "how long each mood is kept")
        if self._mode.value == "interrupt":
            return InterruptSettings(type="interrupt", minimum_seconds=minimum)
        if self._mode.value == "replace":
            return ReplaceSettings(type="replace", minimum_seconds=minimum)
        margin = _number(self._margin, "the lead")
        meter = self._entered_meter()
        return VoteSettings(
            type="vote", minimum_seconds=minimum, margin_percent=margin, meter=meter
        )

    def _entered_meter(self) -> MeterSettings:
        if self._show_meter.value != "votes":
            return MeterSettings(show=self._show_meter.value)
        if not self._votes.value or self._votes.value < 1:
            raise EditError("Give how many votes it takes for the meter to appear, 1 or more.")
        return MeterSettings(minimum_votes=int(self._votes.value))

    def _current(self) -> GroupSettings | None:
        """The group as it is now, since its triggers can have changed. None for a new one."""
        if self._group is None:
            return None
        for group in self._store.settings.traits[MOOD].groups:
            if group.name == self._group.name:
                return group
        raise EditError("This group was renamed or deleted meanwhile.")

    def _save(self) -> None:
        try:
            group = self._current()
            mode = self._entered_mode()
        except EditError as error:
            self._problem.set_text(str(error))
            return
        name = self._name.value or ""
        if group is None:
            self._apply(lambda settings: add_group(settings, MOOD, name, mode))
        elif mode.type == group.mode.type or not group.triggers:
            self._apply(lambda settings: change_group(settings, MOOD, group.name, name, mode))
        else:
            self._ask_to_switch(group, name, mode)

    def _apply(self, make: Callable[[BeastSettings], Edit]) -> None:
        settings = self._store.settings
        try:
            edit = make(settings)
            if edit.settings != settings:
                self._store.save(edit)
        except EditError as error:
            self._problem.set_text(str(error))
        else:
            self._dialog.close()

    def _ask_to_switch(self, group: GroupSettings, name: str, mode: ModeSettings) -> None:
        def switch() -> None:
            dialog.close()
            self._apply(lambda settings: change_group(settings, MOOD, group.name, name, mode))

        title = MODES[mode.type][0]
        with ui.dialog().props("persistent") as dialog, ui.card().classes("form"):
            ui.label(f'Switch to "{title}"?').classes("heading")
            ui.label(
                "This group forgets everything chat has asked for so far, including redeems that "
                "are still active. Undo can't bring that back."
            )
            ui.label("The other groups aren't affected.").classes("hint")
            with ui.element("div").classes("buttons"):
                ui.button("Switch", on_click=switch).props("no-caps color=negative")
                ui.button("Don't switch", on_click=dialog.close).props("no-caps flat")
        dialog.on("hide", dialog.delete)
        dialog.open()

    def _delete(self) -> None:
        try:
            group = self._current()
        except EditError as error:
            self._problem.set_text(str(error))
            return
        assert group
        if group.triggers:
            self._ask_about_triggers(group)
        else:
            self._delete_now(group, None)

    def _delete_now(self, group: GroupSettings, move_to: str | None) -> None:
        self._apply(lambda settings: delete_group(settings, MOOD, group.name, move_to))

    def _ask_about_triggers(self, group: GroupSettings) -> None:
        groups = self._store.settings.traits[MOOD].groups
        others = [other.name for other in groups if other.name != group.name]

        def confirm() -> None:
            dialog.close()
            self._delete_now(group, other.value if choice.value == "move" else None)

        with ui.dialog().props("persistent") as dialog, ui.card().classes("form"):
            ui.label(f'Delete "{group.name}"?').classes("heading")
            count = len(group.triggers)
            ui.label(f"It has {count} trigger{'' if count == 1 else 's'}.")
            choice = ui.radio(
                {"move": "Move them to another group", "delete": "Delete them too"},
                value="move" if others else "delete",
            )
            choice.set_visibility(bool(others))
            other = ui.select(others, value=others[0] if others else None, label="The other group")
            other.bind_visibility_from(choice, "value", value="move")
            with ui.element("div").classes("buttons"):
                ui.button("Delete group", on_click=confirm).props("no-caps color=negative")
                ui.button("Cancel", on_click=dialog.close).props("no-caps flat")
        dialog.on("hide", dialog.delete)
        dialog.open()


def _number(field: ui.number, what: str) -> float:
    if field.value is None or field.value < 0:
        raise EditError(f"Give {what}, 0 or more.")
    return float(field.value)
