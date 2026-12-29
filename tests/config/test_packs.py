"""Beast packs and backups. The dummy "other" beast stands for one that someone shared."""

import asyncio
import json
import zipfile
from pathlib import Path
from typing import Any

import pytest

from chat_beast import __version__
from chat_beast.config import BeastStore, OpenedPack, Packs, copy_sample, load_beast, packs
from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import Edit, EditError, add_rule, change_value, make_rule

PNG = b"\x89PNG\r\n\x1a\n..."
RULE = {
    "when": {"type": "trait_changed", "trait": "mood", "new": "angry"},
    "do": {"type": "run_command", "command": {"id": "123", "name": "Red lights"}},
}


class Folder:
    """A beast's folder with everything around it."""

    def __init__(self, folder: Path) -> None:
        self.beast = folder / "beast"
        self.backups = folder / "Backups"
        folder.mkdir()
        copy_sample(self.beast)
        self.applied: list[Edit] = []
        self.store = BeastStore(load_beast(self.beast), self.beast, self.applied.append)
        self.store.save(add_rule(self.store.settings, make_rule(RULE)))
        self.packs = Packs(self.store, self.beast, self.backups)

    @property
    def settings(self) -> BeastSettings:
        return self.store.settings

    @property
    def images(self) -> set[str]:
        return {file.name for file in (self.beast / "images").iterdir()}

    def rename(self, mood: str, name: str, image: bytes | None = None) -> None:
        file = self.store.name_for_image(f"{name}.png", image) if image else None
        edit = change_value(self.settings, "mood", mood, name, file, default=False)
        self.store.save(edit, {file: image} if file and image else None)

    def export(self, file: Path) -> Path:
        asyncio.run(self.packs.export(file))
        return file

    def open(self, file: Path) -> OpenedPack:
        return asyncio.run(self.packs.open_import(file, file.name))

    def use(self, pack: OpenedPack) -> None:
        asyncio.run(self.packs.use(pack))


@pytest.fixture
def mine(tmp_path: Path) -> Folder:
    return Folder(tmp_path / "mine")


@pytest.fixture
def pack(tmp_path: Path) -> Path:
    """A pack of another beast, with a mood that has an image of its own."""
    other = Folder(tmp_path / "other")
    other.rename("happy", "joyful", PNG)
    return other.export(tmp_path / "cat.beastpack")


def rewrite(pack: Path, beast: dict[str, Any] | None = None, **files: bytes | None) -> None:
    """Change what's in a pack. `None` takes a file out."""
    with zipfile.ZipFile(pack) as archive:
        content: dict[str, bytes | None] = {name: archive.read(name) for name in archive.namelist()}
    data = json.loads(content["beast.json"] or b"") | (beast or {})
    content |= {"beast.json": json.dumps(data).encode(), **files}
    with zipfile.ZipFile(pack, "w") as archive:
        for name, part in content.items():
            if part is not None:
                archive.writestr(name, part)


def test_an_exported_pack_has_the_used_images_and_no_command_ids(
    mine: Folder, tmp_path: Path
) -> None:
    mine.rename("happy", "joyful", PNG)
    with zipfile.ZipFile(mine.export(tmp_path / "pack")) as archive:
        names = set(archive.namelist())
        beast = json.loads(archive.read("beast.json"))
        assert archive.read("images/joyful-1.png") == PNG
        made_with = json.loads(archive.read("made-with.json"))
    images = {f"images/{name}" for name in mine.images - {"happy.svg"}}
    assert names == {"beast.json", "made-with.json", *images}
    assert made_with == {"chat_beast": __version__}
    assert beast["version"] == 1
    assert beast["rules"][0]["do"]["command"] == {"name": "Red lights"}
    assert mine.settings.rules[0].do.command.id == "123"


def test_an_imported_beast_replaces_the_current_one(mine: Folder, pack: Path) -> None:
    before = mine.settings
    opened = mine.open(pack)
    assert mine.settings is before
    assert "joyful-1.png" in mine.packs.opened_images
    mine.use(opened)
    assert "joyful" in mine.settings.traits["mood"].values
    assert load_beast(mine.beast) == mine.settings
    assert mine.applied[-1].settings == mine.settings
    assert (mine.beast / "images" / "joyful-1.png").read_bytes() == PNG
    assert not mine.packs.opened_images
    assert mine.store.last_edit
    assert mine.store.last_edit.description == 'Imported "cat.beastpack"'
    mine.store.undo()
    assert load_beast(mine.beast) == before


def test_images_that_are_already_there_are_used_again(mine: Folder, tmp_path: Path) -> None:
    images = mine.images
    mine.use(mine.open(mine.export(tmp_path / "pack")))
    assert mine.images == images


def test_an_image_never_replaces_another_one_of_the_same_name(mine: Folder, pack: Path) -> None:
    mine.rename("sad", "gloomy", PNG)
    mine.rename("happy", "joyful", PNG + b"mine")
    opened = mine.open(pack)
    assert "joyful-2.png" in opened.images
    mine.use(opened)
    assert (mine.beast / "images" / "joyful-1.png").read_bytes() == PNG + b"mine"
    assert (mine.beast / "images" / "joyful-2.png").read_bytes() == PNG


def test_a_pack_that_isnt_used_leaves_nothing_behind(mine: Folder, pack: Path) -> None:
    images, before = mine.images, mine.settings
    asyncio.run(mine.packs.close(mine.open(pack)))
    assert mine.images == images
    assert mine.settings is before
    assert mine.packs.backups() == []
    assert not mine.packs.opened_images


def test_images_that_cant_be_deleted_yet_are_deleted_later(
    mine: Folder, pack: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    images = mine.images
    opened = mine.open(pack)
    unlink, attempts = Path.unlink, []

    def refuse_once(file: Path, missing_ok: bool = False) -> None:
        attempts.append(file)
        if len(attempts) == 1:
            raise PermissionError
        unlink(file, missing_ok)

    monkeypatch.setattr(packs, "DELETE_AGAIN_SECONDS", 0)
    monkeypatch.setattr(Path, "unlink", refuse_once)
    asyncio.run(mine.packs.close(opened))
    assert len(attempts) == 2
    assert mine.images == images


def test_closing_a_pack_after_using_it_changes_nothing(mine: Folder, pack: Path) -> None:
    opened = mine.open(pack)
    mine.use(opened)
    asyncio.run(mine.packs.close(opened))
    assert "joyful-1.png" in mine.images
    with pytest.raises(EditError, match="isn't open anymore"):
        mine.use(opened)


def test_a_backup_brings_everything_back(mine: Folder, pack: Path) -> None:
    before = mine.settings
    mine.use(mine.open(pack))
    [backup] = mine.packs.backups()
    assert [file.name for file in mine.backups.iterdir()] == [backup.file_name]
    mine.use(asyncio.run(mine.packs.open_backup(backup)))
    assert mine.settings == before
    assert mine.settings.rules[0].do.command.id == "123"
    assert mine.store.last_edit
    assert mine.store.last_edit.description.startswith("Restored the backup from ")
    assert len(mine.packs.backups()) == 2


def test_a_backup_can_be_restored_after_its_images_are_gone(mine: Folder, pack: Path) -> None:
    content = (mine.beast / "images" / "happy.svg").read_bytes()
    mine.use(mine.open(pack))
    (mine.beast / "images" / "happy.svg").unlink()
    mine.use(asyncio.run(mine.packs.open_backup(mine.packs.backups()[0])))
    assert (mine.beast / "images" / "happy-1.svg").read_bytes() == content


def test_an_imported_backup_loses_its_command_ids(mine: Folder, pack: Path) -> None:
    mine.use(mine.open(pack))
    [backup] = mine.packs.backups()
    opened = mine.open(mine.backups / backup.file_name)
    assert [rule.do.command.id for rule in opened.settings.rules] == [None]


def test_without_a_backup_nothing_is_replaced(
    mine: Folder, pack: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = mine.settings
    opened = mine.open(pack)

    def fail(*_: object) -> None:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(packs, "replace", fail)
        with pytest.raises(EditError, match=r"couldn't be backed up.*disk full"):
            mine.use(opened)
    assert mine.settings is before
    assert list(mine.backups.iterdir()) == []
    mine.use(opened)  # It can be tried again.


@pytest.mark.parametrize("name", ["../../evil.png", "..\\evil.png", "C:evil.png", "NUL.png"])
def test_images_only_get_safe_names(mine: Folder, pack: Path, name: str) -> None:
    layers = [{"name": "beast", "images": [{"show": name}]}]
    rewrite(pack, {"layers": layers}, **{f"images/{name}": PNG, "../evil.png": PNG})
    if "/" in name or "\\" in name:
        with pytest.raises(EditError, match="has mistakes"):
            mine.open(pack)
    else:
        [image] = mine.open(pack).images
        assert image in {"C_evil-1.png", "NUL-1.png"}
    assert not list(mine.beast.parent.parent.glob("**/evil.png"))


@pytest.mark.parametrize(
    ("beast", "files", "message"),
    [
        ({"version": 2}, {}, "made by a newer Chat Beast"),
        ({"layers": [{}]}, {}, "The beast in this pack has mistakes"),
        ({}, {"beast.json": None}, "isn't a beast pack"),
        ({}, {"beast.json": b"{"}, "isn't valid JSON"),
        ({}, {"beast.json": b"[" * 100_000}, "can't be read|isn't valid JSON"),
        ({}, {"images/joyful-1.png": None}, "missing from the pack: joyful-1.png"),
        ({}, {"images/joyful-1.png": b"MZ"}, '"joyful-1.png" isn\'t an image that works'),
    ],
)
def test_bad_packs_are_refused(
    mine: Folder, pack: Path, beast: dict[str, Any], files: dict[str, bytes | None], message: str
) -> None:
    images = mine.images
    rewrite(pack, beast, **files)
    with pytest.raises(EditError, match=message):
        mine.open(pack)
    assert mine.images == images


UNKNOWN = {"glitter": True}
"""A setting that only a newer version could know."""


def made_with(version: object) -> dict[str, bytes]:
    return {"made-with.json": json.dumps({"chat_beast": version}).encode()}


@pytest.mark.parametrize(
    ("beast", "files"),
    [
        (UNKNOWN, {}),
        ({"version": 2}, {}),
        ({}, {"images/joyful-1.png": b"a new kind of image"}),
    ],
)
def test_a_pack_that_needs_a_newer_version_says_so(
    mine: Folder,
    pack: Path,
    monkeypatch: pytest.MonkeyPatch,
    beast: dict[str, Any],
    files: dict[str, bytes],
) -> None:
    monkeypatch.setattr(packs, "__version__", "1.9.0")
    images = mine.images
    rewrite(pack, beast, **files, **made_with("1.10.0"))
    with pytest.raises(EditError) as error:
        mine.open(pack)
    assert str(error.value) == (
        "This beast pack was made with Chat Beast 1.10.0, and you have 1.9.0. "
        "Update Chat Beast to use it."
    )
    assert mine.images == images


def test_a_backup_that_needs_a_newer_version_says_so(mine: Folder, pack: Path) -> None:
    mine.use(mine.open(pack))
    [backup] = mine.packs.backups()
    rewrite(mine.backups / backup.file_name, UNKNOWN, **made_with("99.0.0"))
    with pytest.raises(EditError, match=r"This backup was made with Chat Beast 99\.0\.0"):
        asyncio.run(mine.packs.open_backup(backup))


def test_a_pack_from_a_newer_version_opens_if_it_can(mine: Folder, pack: Path) -> None:
    rewrite(pack, None, **made_with("99.0.0"))
    assert "joyful" in mine.open(pack).settings.traits["mood"].values


@pytest.mark.parametrize(
    "files",
    [
        made_with("0.9.0"),
        made_with(__version__),
        made_with("99.0"),
        made_with("99.0.0 <b>"),
        made_with(99),
        {"made-with.json": None},
        {"made-with.json": b"["},
        {"made-with.json": b"\xff"},
        {"made-with.json": b"[]"},
        {"made-with.json": made_with("99.0.0")["made-with.json"] + b" " * 1000},
    ],
)
def test_without_a_newer_version_the_mistakes_are_shown(
    mine: Folder, pack: Path, files: dict[str, bytes | None]
) -> None:
    rewrite(pack, UNKNOWN, **files)
    with pytest.raises(EditError, match="The beast in this pack has mistakes"):
        mine.open(pack)


@pytest.mark.parametrize("cut", [0, 10, 2000])
def test_other_and_damaged_files_are_refused(mine: Folder, pack: Path, cut: int) -> None:
    images = mine.images
    pack.write_bytes(pack.read_bytes()[:cut])
    with pytest.raises(EditError, match="isn't a beast pack, or the file is damaged"):
        mine.open(pack)
    assert mine.images == images


def test_a_damaged_image_is_noticed(mine: Folder, pack: Path) -> None:
    images = mine.images
    pack.write_bytes(pack.read_bytes().replace(PNG, PNG[:-1] + b"!"))
    with pytest.raises(EditError, match="damaged"):
        mine.open(pack)
    assert mine.images == images


def test_a_pack_that_unpacks_to_too_much_is_refused(
    mine: Folder, pack: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(packs, "MAX_MEGABYTES", 0.001)
    with pytest.raises(EditError, match="take up more than"):
        mine.open(pack)


def test_backups_are_listed_newest_first(mine: Folder, pack: Path) -> None:
    for _ in range(3):  # Within the same second, usually.
        mine.use(mine.open(pack))
    (mine.backups / "notes.txt").touch()
    backups = mine.packs.backups()
    assert len(backups) == 3
    assert backups[0].time >= backups[1].time >= backups[2].time


def test_a_new_beast_is_empty_and_the_old_one_is_backed_up(mine: Folder) -> None:
    mine.rename("neutral", "neutral", PNG)
    before = mine.settings
    mine.use(asyncio.run(mine.packs.open_new()))
    mood = mine.settings.traits["mood"]
    assert (mood.values, mood.default, mood.groups) == (("neutral",), "neutral", ())
    assert mine.settings.rules == ()
    [layer] = mine.settings.layers
    assert [image.show for image in layer.images] == ["neutral.svg"]
    assert load_beast(mine.beast) == mine.settings
    assert mine.applied[-1].description == "Started a new beast"
    [backup] = mine.packs.backups()
    mine.use(asyncio.run(mine.packs.open_backup(backup)))
    assert mine.settings == before


def test_a_new_beast_gets_its_picture_even_if_that_name_is_taken(mine: Folder) -> None:
    (mine.beast / "images" / "neutral.svg").write_text("<svg>mine</svg>", encoding="utf-8")
    mine.use(asyncio.run(mine.packs.open_new()))
    assert mine.settings.layers[0].images[0].show == "neutral-1.svg"
    assert "neutral-1.svg" in mine.images
