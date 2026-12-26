"""The Moods tab: adding, changing and deleting moods and their images (ADR 0024)."""

from collections.abc import Callable
from urllib.parse import quote

from nicegui import events, ui

from chat_beast.core.editing import (
    MAX_NAME_LENGTH,
    Edit,
    EditError,
    Use,
    add_value,
    change_value,
    delete_value,
    image_of,
    rules_using,
    uses,
)
from chat_beast.core.rules import Rule
from chat_beast.gui.parts import MOOD, Store, keep_fresh
from chat_beast.gui.words import describe_event, describe_rule

MAX_IMAGE_MEGABYTES = 50


def moods_tab(store: Store) -> None:
    # Forms are kept apart from the cards, so that they stay open when the cards are refreshed.
    forms = ui.element("div")

    def open_form(mood: str | None) -> None:
        with forms:
            _MoodForm(store, mood)

    keep_fresh(lambda: store.settings, lambda: _cards(store, open_form))


def _cards(store: Store, open_form: Callable[[str | None], None]) -> None:
    trait = store.settings.traits[MOOD]
    ui.label("Click a mood to change it. Saved changes also show on stream.").classes("warning")
    with ui.element("div").classes("cards"):
        for mood in trait.values:
            card = ui.element("button").classes("card")
            card.on("click", lambda _, mood=mood: open_form(mood))
            with card:
                _picture(image_of(store.settings, MOOD, mood))
                ui.label(mood).classes("name")
                if mood == trait.default:
                    ui.label("Default").classes("hint")
    ui.button("Add mood", on_click=lambda: open_form(None)).props("no-caps")


def _picture(image: str | None) -> ui.element:
    picture = ui.element("img").classes("picture").props('alt=""')
    if image:
        picture.props["src"] = f"/images/{quote(image)}"
    return picture


class _MoodForm:
    """The form for one mood, or for a new one."""

    def __init__(self, store: Store, mood: str | None) -> None:
        self._store = store
        self._mood = mood
        self._new_image: tuple[str, bytes] | None = None
        self._image_works = True
        is_default = mood is not None and mood == store.settings.traits[MOOD].default

        with ui.dialog().props("persistent") as self._dialog, ui.card().classes("form"):
            ui.label(f"Change {mood}" if mood else "Add a mood").classes("heading")
            self._name = ui.input("Name", value=mood or "").props(f"maxlength={MAX_NAME_LENGTH}")
            self._image_input()
            self._default = ui.switch("Default mood", value=is_default)
            if is_default:
                self._default.disable()
                ui.label("To change the default, choose it in another mood's form.").classes("hint")
            self._problem = ui.label().classes("rejected")
            with ui.element("div").classes("buttons"):
                ui.button("Save", on_click=self._save).props("no-caps")
                ui.button("Cancel", on_click=self._dialog.close).props("no-caps flat")
                if mood and not is_default:
                    ui.button("Delete", on_click=self._delete).props("no-caps flat color=negative")
        self._dialog.on("hide", self._dialog.delete)
        self._dialog.open()

    def _image_input(self) -> None:
        image = image_of(self._store.settings, MOOD, self._mood) if self._mood else None
        picture = _picture(image)
        picture.on("error", lambda: self._image_shown(False))
        picture.on("load", lambda: self._image_shown(True))
        upload = (
            ui.upload(
                on_upload=self._receive,
                on_rejected=lambda: self._problem.set_text(
                    f"Choose one image of at most {MAX_IMAGE_MEGABYTES} MB."
                ),
                max_file_size=MAX_IMAGE_MEGABYTES * 1024 * 1024,
                auto_upload=True,
            )
            .props('accept="image/*"')
            .classes("upload")
        )
        # The browser shows the chosen file itself, so it doesn't have to be sent back.
        show = f"getHtmlElement({picture.id}).src = URL.createObjectURL(files[0])"
        upload.on("added", js_handler=f"(files) => {{ {show} }}")
        button = ui.button("Choose an image").props("no-caps outline")
        button.on("click", js_handler=f"() => runMethod({upload.id}, 'pickFiles', [])")

    def _image_shown(self, works: bool) -> None:
        self._image_works = works
        self._problem.set_text("" if works else "This image can't be shown. Choose another one.")

    async def _receive(self, upload: events.UploadEventArguments) -> None:
        self._new_image = (upload.file.name, await upload.file.read())
        upload.sender.run_method("reset")  # So that another one can be chosen.

    def _save(self) -> None:
        try:
            if not self._image_works:
                raise EditError("This image can't be shown. Choose another one.")
            images = {}
            image = None
            if self._new_image:
                image = self._store.name_for_image(*self._new_image)
                images[image] = self._new_image[1]
            edit = self._edit(image)
            if edit.settings != self._store.settings:
                self._store.save(edit, images)
        except EditError as error:
            self._problem.set_text(str(error))
        else:
            self._dialog.close()

    def _edit(self, image: str | None) -> Edit:
        settings, name, default = self._store.settings, self._name.value, self._default.value
        if self._mood is not None:
            return change_value(settings, MOOD, self._mood, name, image, default)
        if image is None:
            raise EditError("Choose an image.")
        return add_value(settings, MOOD, name, image, default)

    def _delete(self) -> None:
        assert self._mood is not None
        triggers = uses(self._store.settings, MOOD, self._mood)
        rules = rules_using(self._store.settings, MOOD, self._mood)
        if triggers or rules:
            _ask_about_uses(self._mood, self._store, triggers, rules, self._delete_now)
        else:
            self._delete_now(None)

    def _delete_now(self, replacement: str | None) -> None:
        assert self._mood is not None
        try:
            self._store.save(delete_value(self._store.settings, MOOD, self._mood, replacement))
        except EditError as error:
            self._problem.set_text(str(error))
        else:
            self._dialog.close()


def _ask_about_uses(
    mood: str,
    store: Store,
    triggers: list[Use],
    rules: list[Rule],
    delete: Callable[[str | None], None],
) -> None:
    trait = store.settings.traits[MOOD]

    def confirm() -> None:
        dialog.close()
        delete(replacement.value if choice.value == "switch" else None)

    with ui.dialog().props("persistent") as dialog, ui.card().classes("form"):
        ui.label(f"Delete {mood}?").classes("heading")
        ui.label("These use it:")
        with ui.element("ul"):
            for use in triggers:
                with ui.element("li"):
                    names = ", ".join(describe_event(event) for event in use.events)
                    ui.label(f"Trigger {use.position + 1}: {names}")
            for rule in rules:
                with ui.element("li"):
                    ui.label(f"Command: {describe_rule(rule)}")
        choice = ui.radio(
            {"switch": "Switch them to another mood", "delete": "Delete them too"}, value="switch"
        )
        others = [other for other in trait.values if other != mood]
        replacement = ui.select(others, value=trait.default, label="The other mood")
        replacement.bind_visibility_from(choice, "value", value="switch")
        with ui.element("div").classes("buttons"):
            ui.button("Delete mood", on_click=confirm).props("no-caps color=negative")
            ui.button("Cancel", on_click=dialog.close).props("no-caps flat")
    dialog.on("hide", dialog.delete)
    dialog.open()
