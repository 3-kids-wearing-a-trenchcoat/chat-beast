from pathlib import Path

import pytest

from chat_beast.config import BeastStore, copy_sample, load_beast
from chat_beast.config import store as store_module
from chat_beast.core.editing import Edit, EditError, change_value, delete_value, place

PNG = b"\x89PNG\r\n\x1a\n..."


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    folder = tmp_path / "beast"
    copy_sample(folder)
    return folder


@pytest.fixture
def applied() -> list[Edit]:
    return []


@pytest.fixture
def store(folder: Path, applied: list[Edit]) -> BeastStore:
    return BeastStore(load_beast(folder), folder, applied.append)


def test_an_edit_is_saved_and_applied(store: BeastStore, folder: Path, applied: list[Edit]) -> None:
    name = store.name_for_image("My cat!.jpeg", PNG)
    edit = change_value(store.settings, "mood", "happy", "joyful", name, default=False)
    store.save(edit, {name: PNG})
    assert name == "My cat-1.png"
    assert (folder / "images" / name).read_bytes() == PNG
    assert (folder / "images" / "happy.svg").exists()
    assert load_beast(folder) == store.settings == edit.settings
    assert applied == [edit]


def test_undo_takes_back_the_last_edit_once(store: BeastStore, folder: Path) -> None:
    original = store.settings
    store.save(delete_value(original, "mood", "angry", None))
    assert store.last_edit and store.last_edit.description == 'Deleted "angry"'
    store.undo()
    assert load_beast(folder) == store.settings == original
    assert store.last_edit is None
    store.undo()
    assert store.settings == original


def test_a_failed_save_changes_nothing(
    store: BeastStore, applied: list[Edit], monkeypatch: pytest.MonkeyPatch
) -> None:
    original = store.settings

    def fail(*_: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(store_module, "save_beast", fail)
    with pytest.raises(EditError, match="disk full"):
        store.save(place(original, {"x_percent": 0}))
    assert store.settings is original
    assert (applied, store.last_edit) == ([], None)


def test_an_edit_of_outdated_settings_is_refused(store: BeastStore) -> None:
    outdated = place(store.settings, {"x_percent": 0})
    store.save(place(store.settings, {"y_percent": 0}))
    with pytest.raises(EditError, match="changed meanwhile"):
        store.save(outdated)


@pytest.mark.parametrize(
    ("content", "extension"),
    [
        (PNG, ".png"),
        (b"\xff\xd8\xff\xe0", ".jpg"),
        (b"GIF89a", ".gif"),
        (b"RIFF\x00\x00\x00\x00WEBPVP8 ", ".webp"),
        (b'<?xml version="1.0"?>\n<svg xmlns="...">', ".svg"),
    ],
)
def test_images_are_recognized_by_their_content(
    store: BeastStore, content: bytes, extension: str
) -> None:
    assert store.name_for_image("../..\\evil.exe", content).endswith(f"-1{extension}")
    assert "/" not in store.name_for_image("../a/b", content)


def test_a_new_image_never_replaces_another(store: BeastStore, folder: Path) -> None:
    (folder / "images" / "cat-1.png").touch()
    assert store.name_for_image("cat.png", PNG) == "cat-2.png"


@pytest.mark.parametrize("content", [b"", b"hello", b"<html><body>"])
def test_other_files_are_refused(store: BeastStore, content: bytes) -> None:
    with pytest.raises(EditError, match="PNG"):
        store.name_for_image("cat.png", content)
