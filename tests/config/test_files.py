import json
from pathlib import Path
from typing import Any

import pytest

from chat_beast.config import ConfigError, copy_sample, files, load_beast, save_beast
from chat_beast.config.migrations import upgrade
from chat_beast.core.placement import Placement


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """A folder with a copy of the sample beast."""
    folder = tmp_path / "beast"
    copy_sample(folder)
    return folder


def read(folder: Path) -> Any:
    return json.loads((folder / "beast.json").read_text(encoding="utf-8"))


def change(folder: Path, **fields: object) -> None:
    (folder / "beast.json").write_text(json.dumps({**read(folder), **fields}), encoding="utf-8")


def test_the_sample_beast_is_valid(folder: Path) -> None:
    assert load_beast(folder).traits["mood"].default == "neutral"


def test_saving_and_loading_gives_the_same_beast(folder: Path) -> None:
    settings = load_beast(folder)
    save_beast(settings, folder)
    assert load_beast(folder) == settings
    assert read(folder)["version"] == 1
    assert sorted(file.name for file in folder.iterdir()) == ["beast.json", "images"]


def test_a_beast_without_a_placement_gets_the_default(folder: Path) -> None:
    data = read(folder)
    del data["placement"]
    (folder / "beast.json").write_text(json.dumps(data), encoding="utf-8")
    assert load_beast(folder).placement == Placement(
        height_percent=35, x_percent=100, y_percent=100
    )


@pytest.mark.parametrize("field", [{"height_percent": 0}, {"x_percent": 101}, {"y_percent": -1}])
def test_a_placement_outside_the_screen_is_a_mistake(folder: Path, field: dict[str, int]) -> None:
    change(folder, placement=field)
    with pytest.raises(ConfigError, match=f"placement.{next(iter(field))}"):
        load_beast(folder)


def test_the_groups_are_saved_in_their_order(folder: Path) -> None:
    traits = read(folder)["traits"]
    traits["mood"]["groups"].reverse()
    change(folder, traits=traits)
    settings = load_beast(folder)
    save_beast(settings, folder)
    groups = read(folder)["traits"]["mood"]["groups"]
    assert [(group["name"], group["mode"]["type"]) for group in groups] == [
        ("Emotes", "vote"),
        ("Redeems", "replace"),
        ("Thanks", "turns"),
    ]
    assert groups[1]["triggers"] == traits["mood"]["groups"][1]["triggers"]


def test_a_failed_save_keeps_the_old_file(folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load_beast(folder)
    before = (folder / "beast.json").read_bytes()

    def fail(*_: object, **__: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr("os.fsync", fail)
    with pytest.raises(OSError, match="disk full"):
        save_beast(settings, folder)
    assert (folder / "beast.json").read_bytes() == before
    assert sorted(file.name for file in folder.iterdir()) == ["beast.json", "images"]


def test_a_missing_beast_is_explained(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="doesn't exist"):
        load_beast(tmp_path)


def test_invalid_json_is_explained_with_its_place(folder: Path) -> None:
    (folder / "beast.json").write_text('{\n  "version": 1,\n  oops\n}', encoding="utf-8")
    with pytest.raises(ConfigError, match=r"isn't valid JSON.*line 3"):
        load_beast(folder)


@pytest.mark.parametrize("content", ["[]", "{}", '{"version": "1"}', '{"version": true}'])
def test_a_file_without_a_version_is_refused(folder: Path, content: str) -> None:
    (folder / "beast.json").write_text(content, encoding="utf-8")
    with pytest.raises(ConfigError, match='no valid "version"'):
        load_beast(folder)


def test_a_newer_file_is_refused_and_kept(folder: Path) -> None:
    change(folder, version=99)
    before = (folder / "beast.json").read_bytes()
    with pytest.raises(ConfigError, match="newer Chat Beast"):
        load_beast(folder)
    assert (folder / "beast.json").read_bytes() == before


def test_every_mistake_is_listed(folder: Path) -> None:
    change(folder, traits={}, layers=[])
    with pytest.raises(ConfigError) as error:
        load_beast(folder)
    assert "- traits: " in str(error.value)
    assert "- layers: " in str(error.value)


def test_a_mood_that_does_not_exist_is_explained(folder: Path) -> None:
    traits = read(folder)["traits"]
    traits["mood"]["groups"][1]["triggers"][1]["value"] = "hungry"
    change(folder, traits=traits)
    with pytest.raises(ConfigError, match=r'"Redeems", trigger 2.*no value called "hungry"'):
        load_beast(folder)


def test_a_missing_image_is_explained(folder: Path) -> None:
    (folder / "images" / "happy.svg").unlink()
    with pytest.raises(ConfigError, match=r"Images missing.*: happy\.svg"):
        load_beast(folder)


def test_images_must_be_in_the_images_folder(folder: Path) -> None:
    change(folder, layers=[{"name": "beast", "images": [{"show": "../beast.json"}]}])
    with pytest.raises(ConfigError, match="should match pattern"):
        load_beast(folder)


def test_a_byte_order_mark_is_accepted(folder: Path) -> None:
    file = folder / "beast.json"
    file.write_text(file.read_text(encoding="utf-8"), encoding="utf-8-sig")
    load_beast(folder)


def test_upgrades_run_one_version_at_a_time() -> None:
    steps = {
        1: lambda data: {**data, "steps": ["1 to 2"]},
        2: lambda data: {**data, "steps": [*data["steps"], "2 to 3"]},
    }
    upgraded = upgrade({"version": 1}, steps, target=3)
    assert upgraded == {"version": 3, "steps": ["1 to 2", "2 to 3"]}


def test_an_old_file_is_backed_up_and_upgraded(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = (folder / "beast.json").read_bytes()
    monkeypatch.setattr(files, "CURRENT_VERSION", 2)
    monkeypatch.setattr(files, "upgrade", lambda data: {**data, "version": 2})
    load_beast(folder)
    assert read(folder)["version"] == 2
    assert (folder / "beast.v1.backup.json").read_bytes() == before


def fail_to_replace(monkeypatch: pytest.MonkeyPatch, times: int) -> None:
    """Act like Windows while another program has the file open."""
    replace = Path.replace
    failures = iter(range(times))

    def busy(self: Path, target: Path) -> Path:
        if next(failures, None) is not None:
            raise PermissionError(13, "Access is denied")
        return replace(self, target)

    monkeypatch.setattr(Path, "replace", busy)
    monkeypatch.setattr(files, "RETRY_SECONDS", 0.001)


def test_saving_waits_while_another_program_reads_the_file(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = load_beast(folder)
    (folder / "beast.json").write_text("old", encoding="utf-8")
    fail_to_replace(monkeypatch, times=3)
    save_beast(settings, folder)
    assert load_beast(folder) == settings


def test_saving_gives_up_when_the_file_stays_open(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = load_beast(folder)
    fail_to_replace(monkeypatch, times=1000)
    with pytest.raises(PermissionError):
        save_beast(settings, folder)
    assert sorted(path.name for path in folder.iterdir()) == ["beast.json", "images"]
