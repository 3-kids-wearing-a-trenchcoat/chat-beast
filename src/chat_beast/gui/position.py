"""The Position tab: placing the beast on a large view of the screen (ADR 0025)."""

from collections.abc import Callable, Mapping
from typing import Any

from nicegui import ui

from chat_beast.core.editing import EditError, place
from chat_beast.gui.parts import REFRESH_SECONDS, Store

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


class _Stage(ui.element, component="stage.js"):
    """The whole screen, on which the beast can be dragged."""

    def __init__(self, on_place: Callable[[dict[str, float]], None]) -> None:
        super().__init__()
        self.on("place", lambda event: on_place(event.args))


def position_tab(store: Store) -> None:
    shown = store.settings.placement

    def save(placement: Mapping[str, Any]) -> None:
        nonlocal shown
        try:
            edit = place(store.settings, placement)
            if edit.settings != store.settings:
                store.save(edit)
                shown = store.settings.placement
        except EditError as error:
            ui.notify(str(error), type="negative")

    def move_to(x: float, y: float) -> None:
        save({"x_percent": x, "y_percent": y})

    ui.label("Drag the beast to where it should stand. On stream, it moves when you let go.")
    stage = _Stage(save)
    with ui.element("div").classes("placing"):
        with ui.element("div").classes("spots"):
            for name, icon, x, y in SPOTS:
                ui.button(icon=icon, on_click=lambda _, x=x, y=y: move_to(x, y)).props(
                    f'flat dense aria-label="{name}"'
                ).tooltip(name)
        with ui.element("div").classes("size"):
            size = ui.slider(min=SMALLEST, max=100, value=shown.height_percent).props(
                'aria-label="Size"'
            )
            label = ui.label()
            size.on("change", lambda event: save({"height_percent": event.args}))
            # Until it's released, only this view shows the new size.
            size.on(
                "update:model-value",
                js_handler=f"(size) => runMethod({stage.id}, 'resize', [size])",
            )
            label.bind_text_from(size, "value", lambda value: f"Size: {value:g}% of the height")

    def update() -> None:
        nonlocal shown
        if store.settings.placement != shown:
            shown = store.settings.placement
            size.set_value(shown.height_percent)

    ui.timer(REFRESH_SECONDS, update)
