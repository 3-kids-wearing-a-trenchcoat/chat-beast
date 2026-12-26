"""The Commands tab: rules that run commands in the stream bot when the beast changes (ADR 0042)."""

from collections.abc import Callable
from typing import Any

from nicegui import ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import (
    Edit,
    EditError,
    add_rule,
    change_rule,
    delete_rule,
    make_rule,
)
from chat_beast.core.rules import CommandError, Rule, RuleRun
from chat_beast.gui.parts import (
    MOOD,
    UNITS,
    CommandRunner,
    EventCommand,
    MixItUp,
    Store,
    keep_fresh,
    unit_for,
)
from chat_beast.gui.words import describe_rule

ANY = ""
"""Stands for any mood in the form, since an empty choice looks as if something were missing."""


def commands_tab[Command: EventCommand](
    store: Store, mix_it_up: MixItUp[Command], runner: CommandRunner
) -> None:
    # Forms are kept apart from the list, so that they stay open when the list is refreshed.
    forms = ui.element("div")

    def open_form(rule: Rule | None) -> None:
        with forms:
            _RuleForm(store, mix_it_up, rule)

    ui.label("Run a command in Mix It Up when the beast's mood changes.")
    ui.label(
        "Test really runs the command, so it can post in chat or change your scene. Simulated "
        "events run commands too."
    ).classes("warning")
    ui.button("Add command", on_click=lambda: open_form(None)).props("no-caps")
    keep_fresh(
        lambda: (store.settings, [runner.problem(rule) for rule in store.settings.rules]),
        lambda: _rules(store.settings, runner, open_form),
    )


def _rules(
    settings: BeastSettings, runner: CommandRunner, open_form: Callable[[Rule], None]
) -> None:
    with ui.column().classes("rows"):
        for rule in settings.rules:
            _row(settings, runner, rule, open_form)


def _row(
    settings: BeastSettings,
    runner: CommandRunner,
    rule: Rule,
    open_form: Callable[[Rule], None],
) -> None:
    sentence = describe_rule(rule)

    async def test() -> None:
        trait = settings.traits[rule.when.trait]
        button.disable()
        await runner.run(RuleRun(rule, rule.when.example(trait.values, trait.default)))
        if button.is_deleted:  # The list was built again meanwhile, to show the result.
            return
        button.enable()
        if runner.problem(rule) is None:
            ui.notify("Mix It Up accepted it. Check that it did what you want.")

    with ui.element("div").classes("rule"):
        edit = ui.element("button").classes("sentence").on("click", lambda: open_form(rule))
        with edit:
            ui.label(sentence)
        button = ui.button("Test", on_click=test).props("outline no-caps")
        button.props["aria-label"] = f"Test: {sentence}"
        if rule.do.command.id is None:
            button.disable()
            ui.label("Open it and choose one of your own commands.").classes("warning")
        elif problem := runner.problem(rule):
            ui.label(f"The last time, it didn't run: {problem}").classes("warning")


class _RuleForm[Command: EventCommand]:
    """The form for one rule, or for a new one."""

    def __init__(self, store: Store, mix_it_up: MixItUp[Command], rule: Rule | None) -> None:
        self._store = store
        self._mix_it_up = mix_it_up
        self._rule = rule
        self._values: list[tuple[ui.element, ui.input, ui.input]] = []

        with ui.dialog().props("persistent") as self._dialog, ui.card().classes("form wide"):
            ui.label("Change command" if rule else "Add a command").classes("heading")
            moods = {ANY: "Any mood"} | {mood: mood for mood in store.settings.traits[MOOD].values}
            with ui.element("div").classes("fields"):
                self._old = ui.select(
                    moods, value=(rule and rule.when.old) or ANY, label="When the mood changes from"
                )
                self._new = ui.select(moods, value=(rule and rule.when.new) or ANY, label="To")
            self._command_select()
            self._own_values()
            self._cooldown()
            self._problem = ui.label().classes("rejected")
            with ui.element("div").classes("buttons"):
                ui.button("Save", on_click=self._save).props("no-caps")
                ui.button("Cancel", on_click=self._dialog.close).props("no-caps flat")
                if rule:
                    ui.button("Delete", on_click=self._delete).props("no-caps flat color=negative")
        self._dialog.on("hide", self._dialog.delete)
        self._dialog.open()

    def _command_select(self) -> None:
        command = self._rule.do.command if self._rule else None
        self._names = {command.id: command.name} if command and command.id else {}
        self._command = ui.select(
            self._names, value=command and command.id, label="Run this command", with_input=True
        )
        if command and command.id is None:
            ui.label(f'It was called "{command.name}" where this beast comes from.').classes("hint")
        with ui.element("div") as self._unreachable:
            self._reason = ui.label().classes("warning")
            ui.button("Try again", on_click=self._load_commands).props("no-caps flat")
        self._unreachable.set_visibility(False)
        ui.timer(0, self._load_commands, once=True)

    async def _load_commands(self) -> None:
        try:
            commands = await self._mix_it_up.available_commands()
            problem = (
                None
                if commands
                else "Mix It Up has no commands of your own yet. Create one there first."
            )
        except CommandError as error:
            commands = []
            problem = f"{error} The Setup tab explains how to connect it."
        if self._dialog.is_deleted:
            return
        self._reason.set_text(problem or "")
        self._unreachable.set_visibility(problem is not None)
        # A chosen command stays, even if it no longer exists. Then the rule says so when it runs.
        chosen = {id: name for id, name in self._names.items() if id == self._command.value}
        self._names = chosen | {command.id: command.name for command in commands if command.id}
        self._command.set_options(self._names)

    def _own_values(self) -> None:
        with ui.element("div"):
            ui.label("Values for the command").classes("subheading")
            ui.label(
                "In the command, $beastold and $beastnew are the old and the new mood. Add your "
                'own, such as one called "message", which is $beastmessage there.'
            ).classes("hint")
            self._value_rows = ui.element("div")
            for name, value in (self._rule.do.values if self._rule else {}).items():
                self._add_value(name, value)
            ui.button("Add value", on_click=lambda: self._add_value()).props("no-caps flat")

    def _add_value(self, name: str = "", value: str = "") -> None:
        def remove() -> None:
            self._values.remove(entry)
            row.delete()

        with self._value_rows, ui.element("div").classes("emote") as row:
            entry = (row, ui.input("Name", value=name), ui.input("Value", value=value))
            ui.button(icon="close", on_click=remove).props('flat dense aria-label="Remove value"')
        self._values.append(entry)

    def _cooldown(self) -> None:
        seconds = self._rule.cooldown_seconds if self._rule else None
        unit = unit_for(seconds or 1)
        with ui.element("div"):
            with ui.element("div").classes("fields"):
                self._pause = ui.number(
                    "At most once every",
                    value=seconds and seconds / unit,
                    min=0,
                    placeholder="No limit",
                ).props("stack-label clearable")
                self._unit = ui.select(UNITS, value=unit).props('aria-label="Unit of time"')
            ui.label(
                "Good for messages and sounds. Leave it empty if another command undoes this one, "
                "such as turning lights off again, or that one may be skipped."
            ).classes("hint")

    def _save(self) -> None:
        def edit(settings: BeastSettings) -> Edit:
            new = make_rule(self._data())
            return change_rule(settings, self._rule, new) if self._rule else add_rule(settings, new)

        self._apply(edit)

    def _delete(self) -> None:
        rule = self._rule
        assert rule is not None
        self._apply(lambda settings: delete_rule(settings, rule))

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

    def _data(self) -> dict[str, Any]:
        """The rule's fields, as in the config file."""
        command = self._command.value
        if command is None:
            raise EditError("Choose a command.")
        values: dict[str, str] = {}
        for _, name_input, value_input in self._values:
            # Streamers may write it as they use it in Mix It Up.
            name = (name_input.value or "").strip().removeprefix("$beast")
            if not name:
                if value_input.value:
                    raise EditError("Give each value a name.")
                continue
            if name in values:
                raise EditError(f'the name "{name}" is already used')
            values[name] = value_input.value or ""
        if self._pause.value is not None and self._pause.value <= 0:
            raise EditError("The time must be more than 0. Leave it empty for no limit.")
        return {
            "when": {
                "type": "trait_changed",
                "trait": MOOD,
                "old": self._old.value or None,
                "new": self._new.value or None,
            },
            "do": {
                "type": "run_command",
                "command": {"id": command, "name": self._names[command]},
                "values": values,
            },
            "cooldown_seconds": self._pause.value and self._pause.value * self._unit.value,
        }
