"""The Triggers tab: the groups of triggers, and the form to edit a trigger (ADR 0055)."""

from collections.abc import Callable
from typing import Any

from nicegui import events, ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import (
    Edit,
    EditError,
    Place,
    add_trigger,
    change_trigger,
    delete_trigger,
    hidden_by,
    make_trigger,
    move_group,
    move_trigger,
    place_of,
)
from chat_beast.core.groups import GroupSettings
from chat_beast.core.triggers import EmotesTrigger, TriggerSettings
from chat_beast.gui.groups import GroupForm, describe_mode
from chat_beast.gui.parts import MOOD, UNITS, Store, keep_fresh, unit_for
from chat_beast.gui.words import describe_trigger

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


def triggers_tab(store: Store) -> None:
    # Forms are kept apart from the list, so that they stay open when the list is refreshed.
    forms = ui.element("div")

    def open_trigger(trigger: TriggerSettings, place: Place) -> None:
        with forms:
            group = store.settings.traits[MOOD].groups[place.group].name
            _TriggerForm(store, trigger, place, group)

    def open_group(group: GroupSettings) -> None:
        with forms:
            GroupForm(store, group)

    def add_trigger() -> None:
        with forms:
            _TriggerForm(store, None, None, None)

    def add_group() -> None:
        with forms:
            GroupForm(store, None)

    ui.label("Saved changes also show on stream.").classes("warning")
    ui.label(
        "A higher group always beats a lower one. When it's done, the lower one shows again if "
        "it has time left. Inside a group, you choose what happens. If one event sets off several "
        "triggers there, the higher one goes first."
    ).classes("hint")
    with ui.element("div").classes("buttons"):
        add = ui.button("Add trigger", on_click=add_trigger).props("no-caps")
        ui.button("Add group", on_click=add_group).props("no-caps outline")
    add.bind_enabled_from(store, "settings", lambda settings: bool(settings.traits[MOOD].groups))
    _GroupList(store, open_trigger, open_group)


class _GroupList:
    def __init__(
        self,
        store: Store,
        open_trigger: Callable[[TriggerSettings, Place], None],
        open_group: Callable[[GroupSettings], None],
    ) -> None:
        self._store = store
        self._open_trigger = open_trigger
        self._open_group = open_group
        self._redraws = 0
        self._to_focus: Place | str | None = None
        """The trigger, or the name of the group, that the arrow keys just moved."""
        self._update = keep_fresh(lambda: (store.settings, self._redraws), self._build)

    def _build(self) -> None:
        settings = self._store.settings
        groups = settings.traits[MOOD].groups
        if not groups:
            ui.label("There are no groups yet. Add one first, and then its triggers.")
            return
        names: dict[int, str] = {}
        columns: dict[int, int] = {}
        rows: dict[int, Place] = {}
        """The groups and the places of the triggers, by the ids of their elements."""

        def drop_group(event: events.SortableEventArguments) -> None:
            self._move_group(settings, names[event.item.id], event.new_index)

        def drop_trigger(event: events.SortableEventArguments) -> None:
            to = Place(columns[event.target.id], event.new_index)
            self._move_trigger(settings, rows[event.item.id], to)

        with ui.column().classes("groups") as outer:
            for position, group in enumerate(groups):
                box = ui.element("div").classes("group")
                box.props["role"] = "group"
                box.props["aria-label"] = group.name
                names[box.id] = group.name
                with box:
                    self._header(settings, group, position)
                    with ui.column().classes("rows") as column:
                        for rank in range(len(group.triggers)):
                            place = Place(position, rank)
                            rows[self._row(settings, place).id] = place
                columns[column.id] = position
                # Triggers can be dragged between all columns that share this name.
                column.make_sortable(
                    on_end=drop_trigger, handle=".grip", group="triggers", ghost_class="dragged"
                )
        outer.make_sortable(on_end=drop_group, handle=".group-grip", ghost_class="dragged")

    def _header(self, settings: BeastSettings, group: GroupSettings, position: int) -> None:
        def step(event: events.GenericEventArguments) -> None:
            to = position + (-1 if event.args == "ArrowUp" else 1)
            if 0 <= to < len(settings.traits[MOOD].groups):
                self._move_group(settings, group.name, to, keep_focus=True)

        with ui.element("div").classes("ranked header"):
            self._grip(f"group {group.name}", step, group.name).classes("group-grip")
            button = ui.element("button").classes("title")
            button.on("click", lambda: self._open_group(group))
            with button:
                ui.label(group.name).classes("subheading")
                ui.label(describe_mode(group.mode)).classes("hint")

    def _row(self, settings: BeastSettings, place: Place) -> ui.element:
        group = settings.traits[MOOD].groups[place.group]
        trigger = group.triggers[place.rank]
        sentence = describe_trigger(trigger)

        def step(event: events.GenericEventArguments) -> None:
            self._step(settings, place, -1 if event.args == "ArrowUp" else 1)

        with ui.element("div").classes("ranked") as row:
            self._grip(sentence, step, place).classes("grip")
            button = ui.element("button").classes("sentence")
            button.on("click", lambda: self._open_trigger(trigger, place))
            with button:
                ui.label(sentence)
            for warning in _warnings(settings, place):
                ui.label(warning).classes("warning")
        return row

    def _grip(
        self,
        name: str,
        step: Callable[[events.GenericEventArguments], None],
        focus: Place | str,
    ) -> ui.button:
        grip = ui.button(icon="drag_indicator").props("flat dense")
        grip.props["aria-label"] = f"Move {name}"
        grip.tooltip("Drag, or use the up and down arrow keys")
        grip.on(
            "keydown",
            step,
            js_handler='(event) => { if (["ArrowUp", "ArrowDown"].includes(event.key)) '
            "{ event.preventDefault(); emit(event.key); } }",
        )
        if focus == self._to_focus:
            self._to_focus = None
            _focus(grip)
        return grip

    def _step(self, settings: BeastSettings, place: Place, by: int) -> None:
        """Move a trigger one place, into the next group past the end of its own."""
        groups = settings.traits[MOOD].groups
        to = Place(place.group, place.rank + by)
        if to.rank < 0:
            above = place.group - 1
            to = Place(above, len(groups[above].triggers) if above >= 0 else 0)
        elif to.rank >= len(groups[place.group].triggers):
            to = Place(place.group + 1, 0)
        if 0 <= to.group < len(groups):
            self._move_trigger(settings, place, to, keep_focus=True)

    def _move_trigger(
        self, settings: BeastSettings, place: Place, to: Place, keep_focus: bool = False
    ) -> None:
        self._move(
            settings,
            lambda: move_trigger(settings, MOOD, place, to),
            to if keep_focus else None,
        )

    def _move_group(
        self, settings: BeastSettings, name: str, to: int, keep_focus: bool = False
    ) -> None:
        self._move(
            settings,
            lambda: move_group(settings, MOOD, name, to),
            name if keep_focus else None,
        )

    def _move(
        self, settings: BeastSettings, make: Callable[[], Edit], to_focus: Place | str | None
    ) -> None:
        try:
            edit = make()
            if edit.settings != settings:
                self._store.save(edit)
                self._to_focus = to_focus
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


def _warnings(settings: BeastSettings, place: Place) -> list[str]:
    groups = settings.traits[MOOD].groups
    group = groups[place.group]
    warnings = []
    winner = hidden_by(group, place.rank)
    if winner is not None:
        other = describe_trigger(group.triggers[winner])
        warnings.append(f"This never counts: {other} is higher and reacts to the same events.")
    votes_below = any(lower.mode.type == "vote" for lower in groups[place.group + 1 :])
    is_emotes = isinstance(group.triggers[place.rank], EmotesTrigger)
    if is_emotes and group.mode.type != "vote" and votes_below:
        warnings.append("Any single chatter can set this off, even during a vote.")
    return warnings


class _TriggerForm:
    """The form for one trigger, or for a new one, which can start as a copy (`trigger` without a
    `place`)."""

    def __init__(
        self,
        store: Store,
        trigger: TriggerSettings | None,
        place: Place | None,
        group: str | None,
    ) -> None:
        """Without a group, it's the one that suits a new trigger."""
        self._store = store
        self._trigger = trigger
        self._place = place
        self._groups = store.settings.traits[MOOD].groups
        self._emotes: list[tuple[ui.element, ui.input, ui.select]] = []
        self._moods = list(store.settings.traits[MOOD].values)
        data: dict[str, Any] = trigger.model_dump() if trigger else {}

        with ui.dialog().props("persistent") as self._dialog, ui.card().classes("form wide"):
            is_new = place is None
            ui.label("Add a trigger" if is_new else "Change trigger").classes("heading")
            self._type = ui.select(
                KINDS, value=data.get("type", "redeem"), label="When", on_change=self._use_type
            )
            self._conditions(data)
            self._mood = self._mood_select(data.get("value"), "Change the mood to")
            self._mood.bind_visibility_from(self._type, "value", lambda kind: kind != "emotes")
            self._duration(data.get("lasts_seconds", 120))
            self._group = ui.select(
                [group.name for group in self._groups],
                value=group or self._usual_group(),
                label="In the group",
            )
            # Without a vote, it would only raise questions. It keeps what was set.
            votes = {group.name for group in self._groups if group.mode.type == "vote"}
            self._meter = ui.switch(
                "Its votes make the vote meter appear",
                value=data.get("brings_up_meter") is not False,
            )
            self._meter.bind_visibility_from(self._group, "value", lambda group: group in votes)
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
        self._bits = _Limits("Bits", data.get("minimum_bits"), data.get("maximum_bits"))
        self._viewers = _Limits("viewers", data.get("minimum_viewers"), data.get("maximum_viewers"))
        with ui.element("div") as donation:
            self._amount = _Limits("amount", data.get("minimum_amount"), data.get("maximum_amount"))
            self._currency = ui.input("Currency, such as USD", value=data.get("currency") or "")
        with ui.element("div") as emotes:
            self._emote_rows = ui.element("div")
            for emote, mood in data.get("emotes", {"": None}).items():
                self._add_emote(emote, mood)
            ui.button("Add emote", on_click=lambda: self._add_emote()).props("no-caps flat")
        fields = {
            "redeem": self._reward,
            "custom": self._name,
            "cheer": self._bits.element,
            "raid": self._viewers.element,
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
        unit = unit_for(seconds)
        with ui.element("div").classes("fields"):
            self._lasts = ui.number("For", value=seconds / unit, min=0)
            self._unit = ui.select(UNITS, value=unit).props('aria-label="Unit of time"')

    def _use_type(self) -> None:
        if self._place is None:
            self._group.set_value(self._usual_group())

    def _usual_group(self) -> str:
        """The highest group that already has this kind of trigger, or else the highest one."""
        for group in self._groups:
            if any(trigger.type == self._type.value for trigger in group.triggers):
                return group.name
        return self._groups[0].name

    def _save(self) -> None:
        def edit(settings: BeastSettings) -> Edit:
            trigger = make_trigger(self._data())
            if self._place is None:
                return add_trigger(settings, MOOD, self._group.value, trigger)
            place = self._current_place(settings)
            return change_trigger(settings, MOOD, place, self._group.value, trigger)

        self._apply(edit)

    def _delete(self) -> None:
        self._apply(lambda settings: delete_trigger(settings, MOOD, self._current_place(settings)))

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
            _TriggerForm(self._store, copy, None, self._group.value)
        self._dialog.close()

    def _current_place(self, settings: BeastSettings) -> Place:
        assert self._trigger is not None and self._place is not None
        return place_of(settings, MOOD, self._trigger, self._place)

    def _data(self) -> dict[str, Any]:
        """The trigger's fields, as in the config file."""
        kind = self._type.value
        data: dict[str, Any] = {"type": kind}
        match kind:
            case "redeem":
                data["reward"] = _filled_in(self._reward, "Give the name of the reward.")
            case "custom":
                data["name"] = _filled_in(self._name, "Give the name of the event.")
            case "cheer":
                data["minimum_bits"], data["maximum_bits"] = self._bits.checked()
            case "raid":
                data["minimum_viewers"], data["maximum_viewers"] = self._viewers.checked()
            case "donation":
                limits = self._amount.checked()
                data["minimum_amount"], data["maximum_amount"] = limits
                if limits != (None, None):
                    problem = "Give the currency of the amount."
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


class _Limits:
    """Fields for the least and the most that something can be."""

    def __init__(self, what: str, minimum: float | None, maximum: float | None) -> None:
        with ui.element("div").classes("fields") as self.element:
            self._minimum = self._field(f"Minimum {what}", minimum)
            self._maximum = self._field(f"Maximum {what}", maximum)

    def _field(self, label: str, value: float | None) -> ui.number:
        field = ui.number(label, value=value, min=0, placeholder="Any")
        return field.props("stack-label clearable")

    def checked(self) -> tuple[float | None, float | None]:
        limits = self._minimum.value, self._maximum.value
        for name, limit in zip(("minimum", "maximum"), limits, strict=True):
            if limit is not None and limit <= 0:
                raise EditError(f"The {name} must be more than 0. Leave it empty for any amount.")
        minimum, maximum = limits
        if minimum is not None and maximum is not None and minimum > maximum:
            raise EditError("The maximum must be at least as much as the minimum.")
        return limits


def _filled_in(field: ui.input, problem: str) -> str:
    text = (field.value or "").strip()
    if not text:
        raise EditError(problem)
    return text
