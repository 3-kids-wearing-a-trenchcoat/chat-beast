import json
from pathlib import Path

import pytest

from chat_beast.config import AppSettings, AppSettingsStore, ConfigError, app_settings
from chat_beast.core.editing import EditError


def test_without_a_file_they_are_the_usual_ones(tmp_path: Path) -> None:
    assert AppSettingsStore(tmp_path).settings == AppSettings(
        port=8420, old_port=None, other_platforms=None, open_admin=True
    )
    assert list(tmp_path.iterdir()) == []


def test_changes_are_saved(tmp_path: Path) -> None:
    store = AppSettingsStore(tmp_path)
    store.change(other_platforms=False)
    store.change(open_admin=False)
    assert store.settings == AppSettings(other_platforms=False, open_admin=False)
    assert AppSettingsStore(tmp_path).settings == store.settings
    assert json.loads((tmp_path / "settings.json").read_text())["version"] == 1


def test_the_first_port_is_remembered_until_the_addresses_are_updated(tmp_path: Path) -> None:
    store = AppSettingsStore(tmp_path)

    def ports() -> tuple[int, int | None]:
        return store.settings.port, store.settings.old_port

    store.change_port(8420)
    assert ports() == (8420, None)
    store.change_port(9000)
    store.change_port(9001)
    store.change_port(9001)
    assert ports() == (9001, 8420)
    store.change_port(8420)
    assert ports() == (8420, None)


def test_a_failed_save_changes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(app_settings, "write", fail)
    store = AppSettingsStore(tmp_path)
    with pytest.raises(EditError, match="disk full"):
        store.change(open_admin=False)
    assert store.settings.open_admin


@pytest.mark.parametrize("content", ["{", '{"version": 1, "port": 80}', '{"version": 2}'])
def test_a_file_that_cant_be_used_is_reported(tmp_path: Path, content: str) -> None:
    (tmp_path / "settings.json").write_text(content)
    with pytest.raises(ConfigError, match=r"settings\.json(.|\n)*If you delete this file"):
        AppSettingsStore(tmp_path)
