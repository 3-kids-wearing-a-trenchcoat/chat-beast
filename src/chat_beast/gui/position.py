"""The Position tab: placing the beast and the vote meter on a large view of the screen (ADRs 0025
and 0029)."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from nicegui import ui

from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import Edit, EditError, place, place_meter
from chat_beast.core.modes import VoteSettings
from chat_beast.gui.parts import MOOD, REFRESH_SECONDS, Store, keep_fresh

SPOTS = [
    ("Top left", "north_west", 0, 0),
    ("Top", "north", 50, 0),
    ("Top right", "north_east", 100, 0),
    ("Left", "west", 0, 50),
    ("Center", "center_focus_strong", 50, 50),
    ("Right", "east", 100, 50),
    ("Bottom left", "south_west", 0, 100),
    ("Bottom", "south", 50, 100),
    ("Bottom right", "south_east", 100, 100),
]
SMALLEST = 5


@dataclass(frozen=True)
class _Item:
    """Something that can be placed."""

    name: str
    trait: str | None
    """The trait whose vote meter it is. None for the beast."""
    size_field: str
    size_of: str
    """What the size is a percentage of."""

    def size(self, settings: BeastSettings) -> float:
        if self.trait is None:
            return settings.placement.height_percent
        return settings.traits[self.trait].meter_placement.width_percent


BEAST = _Item("Beast", None, "height_percent", "height")
METER = _Item("Vote meter", MOOD, "width_percent", "width")


class _Stage(ui.element, component="stage.js"):
    """The whole screen, on which the beast and the vote meter can be dragged."""

    def __init__(self, on_place: Callable[[dict[str, Any]], None]) -> None:
        super().__init__()
        self.on("place", lambda event: on_place(event.args))


def position_tab(store: Store) -> None:
    def save(trait: str | None, placement: dict[str, float]) -> None:
        settings = store.settings
        try:
            edit: Edit
            if trait is None:
                edit = place(settings, placement)
            else:
                edit = place_meter(settings, trait, placement)
            if edit.settings != settings:
                store.save(edit)
        except EditError as error:
            ui.notify(str(error), type="negative")

    def drop(dropped: dict[str, Any]) -> None:
        save(dropped.pop("trait"), dropped)

    ui.label(
        "Drag the beast, or the vote meter if you use it, to where it should stand. On stream, it "
        "moves when you let go."
    )
    stage = _Stage(drop)
    _controls(store, stage, BEAST, save)
    keep_fresh(
        lambda: _uses_meter(store.settings),
        lambda: _controls(store, stage, METER, save) if _uses_meter(store.settings) else None,
    )


def _uses_meter(settings: BeastSettings) -> bool:
    return MOOD in settings.traits and any(
        isinstance(group.mode, VoteSettings) and group.mode.meter.show != "never"
        for group in settings.traits[MOOD].groups
    )


def _controls(
    store: Store, stage: _Stage, item: _Item, save: Callable[[str | None, dict[str, float]], None]
) -> None:
    """Buttons for an item's position, and a slider for its size."""
    shown = item.size(store.settings)

    def move_to(x: float, y: float) -> None:
        save(item.trait, {"x_percent": x, "y_percent": y})

    def resize(percent: float) -> None:
        nonlocal shown
        save(item.trait, {item.size_field: percent})
        shown = item.size(store.settings)  # So that an Undo right after this is noticed.

    with ui.element("div").classes("placing").props(f'role=group aria-label="{item.name}"'):
        ui.label(item.name).classes("subheading")
        with ui.element("div").classes("spots"):
            for name, icon, x, y in SPOTS:
                ui.button(icon=icon, on_click=lambda _, x=x, y=y: move_to(x, y)).props(
                    f'flat dense aria-label="{name}"'
                ).tooltip(name)
        with ui.element("div").classes("size"):
            size = ui.slider(min=SMALLEST, max=100, value=shown).props('aria-label="Size"')
            label = ui.label()
            size.on("change", lambda event: resize(event.args))
            # Until it's released, only this view shows the new size.
            trait = "null" if item.trait is None else f"'{item.trait}'"
            size.on(
                "update:model-value",
                js_handler=f"(size) => runMethod({stage.id}, 'resize', [size, {trait}])",
            )
            label.bind_text_from(
                size, "value", lambda value: f"Size: {value:g}% of the {item.size_of}"
            )

    def update() -> None:
        nonlocal shown
        if item.size(store.settings) != shown:
            shown = item.size(store.settings)
            size.set_value(shown)

    ui.timer(REFRESH_SECONDS, update)
