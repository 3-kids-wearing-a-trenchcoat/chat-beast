"""Saves edits to a beast's folder and applies them to the running beast (ADR 0023)."""

import re
from collections.abc import Callable, Mapping
from pathlib import Path

from chat_beast.config.files import IMAGES_FOLDER, save_beast
from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import Edit, EditError

SIGNATURES = {
    b"\x89PNG\r\n\x1a\n": ".png",
    b"\xff\xd8\xff": ".jpg",
    b"GIF8": ".gif",
}


class BeastStore:
    """The beast's settings, as they are now in its folder."""

    def __init__(
        self, settings: BeastSettings, folder: Path, apply: Callable[[Edit], None]
    ) -> None:
        self.settings = settings
        self.last_edit: Edit | None = None
        """The edit that `undo` takes back."""
        self._folder = folder
        self._apply = apply

    def save(self, edit: Edit, images: Mapping[str, bytes] | None = None) -> None:
        """Save an edit, with the new images it uses, and change the running beast.

        Images are never deleted or replaced, so that undo can bring them back.
        """
        if edit.before is not self.settings:
            raise EditError("The beast was changed meanwhile. Try again.")
        try:
            for name, content in (images or {}).items():
                with (self._folder / IMAGES_FOLDER / name).open("xb") as file:
                    file.write(content)
            save_beast(edit.settings, self._folder)
        except OSError as error:
            raise EditError(f"It couldn't be saved: {error}") from error
        self.settings = edit.settings
        self.last_edit = edit
        self._apply(edit)

    def undo(self) -> None:
        """Take back the last edit. There's nothing to undo after that."""
        if self.last_edit:
            self.save(self.last_edit.undone())
            self.last_edit = None

    def name_for_image(self, original: str, content: bytes) -> str:
        """An unused file name for a new image, with the extension that fits its content."""
        extension = image_type(content)
        if extension is None:
            raise EditError("This isn't an image that works here. Use PNG, GIF, WebP, JPEG or SVG.")
        return unused_name(self._folder / IMAGES_FOLDER, Path(original).stem, extension)


def unused_name(folder: Path, original: str, extension: str) -> str:
    """A safe name for a new file in this folder, similar to the original one."""
    stem = re.sub(r"[^\w -]+", "_", original).strip(" _")[:40] or "image"
    number = 1
    while (folder / f"{stem}-{number}{extension}").exists():
        number += 1
    return f"{stem}-{number}{extension}"


def image_type(content: bytes) -> str | None:
    """The file name extension that fits an image's first bytes, or None if it doesn't work here."""
    for signature, extension in SIGNATURES.items():
        if content.startswith(signature):
            return extension
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    if re.search(rb"<svg[\s>]", content[:4096]):
        return ".svg"
    return None
