"""The Triggers tab: the ranked list of triggers, and the form to edit one (ADR 0027)."""

from collections.abc import Callable
from typing import Any

from nicegui import events, ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import (
    Edit,
    EditError,
    add_trigger,
    change_trigger,
    delete_trigger,
    hidden_by,
    make_trigger,
    move_trigger,
    position_of,
    ranks_in_groups,
)
from chat_beast.core.triggers import EmotesTrigger, Group, TriggerSettings
from chat_beast.gui.parts import MOOD, Store, keep_fresh
from chat_beast.gui.words import describe_trigger

GROUPS = {
    Group.OVERRIDES: ("Overrides", "Always win while they last."),
    Group.HIGH: ("High priority", "Requests that count before any with low priority."),
    Group.LOW: ("Low priority", "Requests that count when there are none with high priority."),
}
STRENGTHS = {
    Group.OVERRIDES: "Override",
    Group.HIGH: "High priority request",
    Group.LOW: "Low priority request",
}
KINDS = {
    "redeem": "Someone redeems a reward",
    "emotes": "Emotes are used in chat",
    "cheer": "Someone cheers Bits",
    "sub": "Someone subscribes",
    "raid": "A raid arrives",
    "donation": "Someone donates",
    "follow": "Someone follows",
    "custom": "A custom event arrives",
}
UNITS = {1: "seconds", 60: "minutes"}


def triggers_tab(store: Store) -> None:
    # Forms are kept apart from the list, so that they stay open when the list is refreshed.
    forms = ui.element("div")

    def open_form(trigger: TriggerSettings | None, position: int | None) -> None:
        with forms:
            _TriggerForm(store, trigger, position)

    ui.label("Higher in the list wins. Saved changes also show on stream.").classes("warning")
    ui.button("Add trigger", on_click=lambda: open_form(None, None)).props("no-caps")
    _TriggerList(store, open_form)


class _TriggerList:
    def __init__(
        self, store: Store, open_form: Callable[[TriggerSettings | None, int | None], None]
    ) -> None:
        self._store = store
        self._open_form = open_form
        self._redraws = 0
        self._to_focus: int | None = None
        """The position of the trigger that the arrow keys just moved."""
        self._update = keep_fresh(lambda: (store.settings, self._redraws), self._build)

    def _build(self) -> None:
        settings = self._store.settings
        ranks = ranks_in_groups(settings)
        columns: dict[int, Group] = {}
        rows: dict[int, int] = {}
        """The groups and the positions of the triggers, by the ids of their elements."""

        def drop(event: events.SortableEventArguments) -> None:
            position, group = rows[event.item.id], columns[event.target.id]
            self._move(settings, position, group, event.new_index)

        for group, (name, explanation) in GROUPS.items():
            ui.label(name).classes("heading")
            ui.label(explanation).classes("hint")
            with ui.column().classes("rows").props(f'role=group aria-label="{name}"') as column:
                for index, position in enumerate(ranks[group]):
                    rows[self._row(settings, position, group, index).id] = position
            columns[column.id] = group
            # Triggers can only be dragged between columns with the same group name.
            column.make_sortable(
                on_end=drop,
                handle=".grip",
                group="overrides" if group is Group.OVERRIDES else "requests",
                ghost_class="dragged",
            )

    def _row(self, settings: BeastSettings, position: int, group: Group, index: int) -> ui.element:
        trigger = settings.triggers[position]
        sentence = describe_trigger(trigger)

        def step(event: events.GenericEventArguments) -> None:
            self._step(settings, position, group, index + (-1 if event.args == "ArrowUp" else 1))

        with ui.element("div").classes("ranked") as row:
            grip = ui.button(icon="drag_indicator").props("flat dense").classes("grip")
            grip.props["aria-label"] = f"Move {sentence}"
            grip.tooltip("Drag, or use the up and down arrow keys")
            grip.on(
                "keydown",
                step,
                js_handler='(event) => { if (["ArrowUp", "ArrowDown"].includes(event.key)) '
                "{ event.preventDefault(); emit(event.key); } }",
            )
            if position == self._to_focus:
                self._to_focus = None
                _focus(grip)
            ui.label(f"{position + 1}.")
            button = ui.element("button").classes("sentence")
            button.on("click", lambda: self._open_form(trigger, position))
            with button:
                ui.label(sentence)
            for warning in _warnings(settings, position):
                ui.label(warning).classes("warning")
        return row

    def _step(self, settings: BeastSettings, position: int, group: Group, index: int) -> None:
        """Move a trigger one place, into the other request group past the end of its own."""
        size = len(ranks_in_groups(settings)[group])
        if index < 0 and group is Group.LOW:
            group = Group.HIGH
            index = len(ranks_in_groups(settings)[group])
        elif index >= size and group is Group.HIGH:
            group, index = Group.LOW, 0
        elif not 0 <= index < size:
            return
        self._move(settings, position, group, index, keep_focus=True)

    def _move(
        self,
        settings: BeastSettings,
        position: int,
        group: Group,
        index: int,
        keep_focus: bool = False,
    ) -> None:
        try:
            edit = move_trigger(settings, position, group, index)
            if edit.settings != settings:
                self._store.save(edit)
                self._to_focus = edit.moved[position] if keep_focus else None
        except EditError as error:
            ui.notify(str(error), type="negative")
            self._redraws += 1  # The browser already shows it in its new place.
        self._update()


def _focus(element: ui.element) -> None:
    """Give a new element the keyboard focus, once the browser has it."""
    element.client.run_javascript(
        f"""(function focus(tries) {{
            const element = getHtmlElement({element.id});
            if (element) element.focus();
            else if (tries) setTimeout(() => focus(tries - 1), 50);
        }})(20)"""
    )


def _warnings(settings: BeastSettings, position: int) -> list[str]:
    trigger = settings.triggers[position]
    warnings = []
    winner = hidden_by(settings, position)
    if winner is not None:
        warnings.append(
            f"This never counts: trigger {winner + 1} reacts to the same events and ranks higher."
        )
    if isinstance(trigger, EmotesTrigger) and trigger.group is Group.OVERRIDES:
        warnings.append("Any single chatter can set this off, even during a vote.")
    return warnings


class _TriggerForm:
    """The form for one trigger, or for a new one, which can start as a copy (`trigger` without a
    `position`)."""

    def __init__(self, store: Store, trigger: TriggerSettings | None, position: int | None) -> None:
        self._store = store
        self._trigger = trigger
        self._position = position
        self._emotes: list[tuple[ui.element, ui.input, ui.select]] = []
        self._moods = list(store.settings.traits[MOOD].values)
        data: dict[str, Any] = trigger.model_dump() if trigger else {}

        with ui.dialog().props("persistent") as self._dialog, ui.card().classes("form wide"):
            is_new = position is None
            ui.label("Add a trigger" if is_new else "Change trigger").classes("heading")
            self._type = ui.select(
                KINDS, value=data.get("type", "redeem"), label="When", on_change=self._use_type
            )
            self._conditions(data)
            self._mood = self._mood_select(data.get("value"), "Change the mood to")
            self._mood.bind_visibility_from(self._type, "value", lambda kind: kind != "emotes")
            self._duration(data.get("lasts_seconds", 120))
            self._group = ui.select(
                STRENGTHS, value=trigger.group if trigger else Group.HIGH, label="As"
            )
            # Outside the vote mode, it would only raise questions. It keeps what was set.
            votes = store.settings.traits[MOOD].mode.type == "vote"
            self._meter = ui.switch(
                "Its votes make the vote meter appear",
                value=data.get("brings_up_meter") is not False,
            )
            self._meter.bind_visibility_from(
                self._group, "value", lambda group: votes and group is not Group.OVERRIDES
            )
            self._problem = ui.label().classes("rejected")
            with ui.element("div").classes("buttons"):
                ui.button("Save", on_click=self._save).props("no-caps")
                ui.button("Cancel", on_click=self._dialog.close).props("no-caps flat")
                if not is_new:
                    ui.button("Duplicate", on_click=self._duplicate).props("no-caps flat")
                    ui.button("Delete", on_click=self._delete).props("no-caps flat color=negative")
        self._dialog.on("hide", self._dialog.delete)
        self._dialog.open()

    def _conditions(self, data: dict[str, Any]) -> None:
        """The fields for every kind of event, of which only the chosen kind's are shown."""
        self._reward = ui.input("Name of the reward", value=data.get("reward", ""))
        self._name = ui.input("Name of the event", value=data.get("name", ""))
        self._bits = _minimum("Minimum Bits", data.get("minimum_bits"))
        self._viewers = _minimum("Minimum viewers", data.get("minimum_viewers"))
        with ui.element("div").classes("fields") as donation:
            self._amount = _minimum("Minimum amount", data.get("minimum_amount"))
            self._currency = ui.input("Currency, such as USD", value=data.get("currency") or "")
        with ui.element("div") as emotes:
            self._emote_rows = ui.element("div")
            for emote, mood in data.get("emotes", {"": None}).items():
                self._add_emote(emote, mood)
            ui.button("Add emote", on_click=lambda: self._add_emote()).props("no-caps flat")
        fields = {
            "redeem": self._reward,
            "custom": self._name,
            "cheer": self._bits,
            "raid": self._viewers,
            "donation": donation,
            "emotes": emotes,
        }
        for kind, field in fields.items():
            field.bind_visibility_from(self._type, "value", value=kind)

    def _add_emote(self, emote: str = "", mood: str | None = None) -> None:
        def remove() -> None:
            self._emotes.remove(entry)
            row.delete()

        with self._emote_rows, ui.element("div").classes("emote") as row:
            entry = (row, ui.input("Emote", value=emote), self._mood_select(mood, "Mood"))
            ui.button(icon="close", on_click=remove).props('flat dense aria-label="Remove emote"')
        self._emotes.append(entry)

    def _mood_select(self, mood: str | None, label: str) -> ui.select:
        return ui.select(self._moods, value=mood, label=label)

    def _duration(self, seconds: float) -> None:
        unit = 60 if seconds >= 60 and seconds % 60 == 0 else 1
        with ui.element("div").classes("fields"):
            self._lasts = ui.number("For", value=seconds / unit, min=0)
            self._unit = ui.select(UNITS, value=unit).props('aria-label="Unit of time"')

    def _use_type(self) -> None:
        # Emotes are plentiful, so their requests start with low priority (ADR 0014).
        if self._group.value is not Group.OVERRIDES:
            self._group.set_value(Group.LOW if self._type.value == "emotes" else Group.HIGH)

    def _save(self) -> None:
        def edit(settings: BeastSettings) -> Edit:
            trigger = make_trigger(self._data())
            if self._position is None:
                return add_trigger(settings, trigger)
            return change_trigger(settings, self._current_position(), trigger)

        self._apply(edit)

    def _delete(self) -> None:
        self._apply(lambda settings: delete_trigger(settings, self._current_position()))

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

    def _duplicate(self) -> None:
        """Open a form for a new trigger that starts with what this form has now."""
        try:
            copy = make_trigger(self._data())
        except EditError as error:
            self._problem.set_text(str(error))
            return
        assert self._dialog.parent_slot is not None
        with self._dialog.parent_slot.parent:
            _TriggerForm(self._store, copy, None)
        self._dialog.close()

    def _current_position(self) -> int:
        assert self._trigger is not None and self._position is not None
        return position_of(self._store.settings, self._trigger, self._position)

    def _data(self) -> dict[str, Any]:
        """The trigger's fields, as in the config file."""
        kind, group = self._type.value, self._group.value
        data: dict[str, Any] = {"type": kind, "trait": MOOD}
        match kind:
            case "redeem":
                data["reward"] = _filled_in(self._reward, "Give the name of the reward.")
            case "custom":
                data["name"] = _filled_in(self._name, "Give the name of the event.")
            case "cheer":
                data["minimum_bits"] = _checked_minimum(self._bits)
            case "raid":
                data["minimum_viewers"] = _checked_minimum(self._viewers)
            case "donation":
                data["minimum_amount"] = _checked_minimum(self._amount)
                if data["minimum_amount"] is not None:
                    problem = "Give the currency of the minimum amount."
                    data["currency"] = _filled_in(self._currency, problem).upper()
            case "emotes":
                data["emotes"] = self._linked_emotes()
        if kind != "emotes":
            if self._mood.value is None:
                raise EditError("Choose a mood.")
            data["value"] = self._mood.value
        if not self._lasts.value or self._lasts.value < 0:
            raise EditError("Give how long it lasts, more than 0.")
        data["lasts_seconds"] = self._lasts.value * self._unit.value
        if group is Group.OVERRIDES:
            data["action"] = "override"
        else:
            data["priority"] = group.name.lower()
            if not self._meter.value:
                data["brings_up_meter"] = False
        return data

    def _linked_emotes(self) -> dict[str, str]:
        emotes: dict[str, str] = {}
        for _, name_input, mood in self._emotes:
            name = (name_input.value or "").strip()
            if not name:
                continue
            if len(name.split()) > 1:
                raise EditError(f'"{name}" has a space in it. Add each emote on its own.')
            if name in emotes:
                raise EditError(f'"{name}" is listed twice.')
            if mood.value is None:
                raise EditError(f'Choose a mood for "{name}".')
            emotes[name] = mood.value
        if not emotes:
            raise EditError("Add at least one emote.")
        return emotes


def _minimum(label: str, value: float | None) -> ui.number:
    return ui.number(label, value=value, min=0, placeholder="Any").props("stack-label clearable")


def _checked_minimum(field: ui.number) -> float | None:
    if field.value is None:
        return None
    if field.value <= 0:
        raise EditError("The minimum must be more than 0. Leave it empty for any amount.")
    return float(field.value)


def _filled_in(field: ui.input, problem: str) -> str:
    text = (field.value or "").strip()
    if not text:
        raise EditError(problem)
    return text
