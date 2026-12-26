"""The installed program. What only Windows can do is replaced here."""

import logging
import shutil
import webbrowser
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import ClassVar

import pytest

from chat_beast import installed, windows
from chat_beast.app import PortTaken
from chat_beast.installed import LOG_FILE, main


class Desktop:
    """What the streamer would see."""

    def __init__(self) -> None:
        self.chosen: Path | None = None
        self.remembered: Path | None = None
        self.is_first = True
        self.opened: list[str] = []
        self.errors: list[str] = []
        self.icon: tuple[Callable[[], object], Callable[[], object]] | None = None


class FakeProgram:
    address = "http://localhost:1234"
    started: ClassVar[list[tuple[Path, Path]]]
    problem: ClassVar[Exception | None] = None

    def __init__(self, beast: Path, port: int, mix_it_up: str, saved_in: Path) -> None:
        self.started.append((beast, saved_in))
        self._quit = False

    def run(self) -> None:
        if self.problem:
            raise self.problem

    def quit(self) -> None: ...


@pytest.fixture(autouse=True)
def log() -> Iterator[None]:
    """Without the handlers of pytest, so that the program sets up its own."""
    root = logging.getLogger()
    before, root.handlers = root.handlers, []
    yield
    close_log()
    root.handlers = before


def close_log() -> None:
    """What happens when the program ends."""
    for handler in logging.getLogger().handlers:
        handler.close()


@pytest.fixture
def desktop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Desktop:
    desktop = Desktop()
    desktop.chosen = tmp_path / "Chat Beast"
    desktop.chosen.mkdir()

    @contextmanager
    def tray_icon(
        open_page: Callable[[], object], quit_program: Callable[[], object]
    ) -> Iterator[None]:
        desktop.icon = open_page, quit_program
        try:
            yield
        finally:
            desktop.icon = None

    monkeypatch.setattr(windows, "chosen_folder", lambda: desktop.chosen)

    def remember(folder: Path) -> None:
        desktop.remembered = folder

    monkeypatch.setattr(windows, "remember_folder", remember)
    monkeypatch.setattr(
        installed, "user_documents_path", lambda: tmp_path / "OneDrive" / "Documents"
    )
    monkeypatch.setattr(windows, "is_first", lambda: desktop.is_first)
    monkeypatch.setattr(windows, "show_error", desktop.errors.append)
    monkeypatch.setattr(windows, "tray_icon", tray_icon)
    monkeypatch.setattr(webbrowser, "open", desktop.opened.append)
    monkeypatch.setattr(installed, "Program", FakeProgram)
    monkeypatch.setattr(FakeProgram, "started", [], raising=False)
    monkeypatch.setattr(FakeProgram, "problem", None)
    return desktop


def test_it_saves_in_the_chosen_folder_and_opens_the_admin_gui(desktop: Desktop) -> None:
    assert main([]) == 0
    assert desktop.chosen
    assert FakeProgram.started == [(desktop.chosen / "beast", desktop.chosen)]
    assert (desktop.chosen / "beast" / "beast.json").is_file()
    assert "Chat Beast has stopped" in (desktop.chosen / LOG_FILE).read_text(encoding="utf-8")
    assert desktop.opened == ["http://localhost:1234/admin"]
    assert desktop.errors == []
    assert desktop.icon is None


def test_a_beast_that_is_already_there_is_kept(desktop: Desktop) -> None:
    main([])
    assert desktop.chosen
    (desktop.chosen / "beast" / "images" / "mine.svg").touch()
    assert main([]) == 0
    assert (desktop.chosen / "beast" / "images" / "mine.svg").exists()


def test_starting_it_again_only_opens_the_admin_gui(desktop: Desktop) -> None:
    desktop.is_first = False
    assert main([]) == 0
    assert desktop.opened == ["http://localhost:8420/admin"]
    assert FakeProgram.started == []


def test_a_missing_folder_is_reported_and_not_replaced(desktop: Desktop) -> None:
    assert desktop.chosen
    shutil.rmtree(desktop.chosen)
    assert main([]) == 1
    assert "isn't there anymore" in desktop.errors[0]
    assert str(desktop.chosen) in desktop.errors[0]
    assert not desktop.chosen.exists()


def test_it_follows_the_documents_when_windows_moves_them(desktop: Desktop, tmp_path: Path) -> None:
    main([])
    assert desktop.chosen
    close_log()  # Windows doesn't move open files.
    moved = tmp_path / "OneDrive" / "Documents" / "Chat Beast"
    moved.parent.mkdir(parents=True)
    desktop.chosen.rename(moved)
    assert main([]) == 0
    assert FakeProgram.started[-1] == (moved / "beast", moved)
    assert desktop.remembered == moved
    assert not desktop.chosen.exists()


def test_a_folder_that_cant_be_written_to_is_reported(desktop: Desktop) -> None:
    assert desktop.chosen
    (desktop.chosen / LOG_FILE).mkdir()  # A stand-in that works on every system.
    assert main([]) == 1
    assert "can't save anything in this folder" in desktop.errors[0]


def test_without_an_installer_it_uses_the_app_data_folder(
    desktop: Desktop, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    desktop.chosen = None
    monkeypatch.setattr(installed, "user_data_path", lambda *_, **__: tmp_path / "data")
    assert main([]) == 0
    assert FakeProgram.started == [(tmp_path / "data" / "beast", tmp_path / "data")]


@pytest.mark.parametrize(
    ("problem", "message"),
    [
        (PortTaken("Port 8420 can't be used."), "can't start.\n\nPort 8420 can't be used."),
        (RuntimeError("oops"), "unexpected error.\n\nRuntimeError('oops')"),
    ],
)
def test_problems_are_shown_and_logged(
    desktop: Desktop, monkeypatch: pytest.MonkeyPatch, problem: Exception, message: str
) -> None:
    monkeypatch.setattr(FakeProgram, "problem", problem)
    assert main([]) == 1
    assert message in desktop.errors[0]
    assert desktop.chosen
    assert "ERROR" in (desktop.chosen / LOG_FILE).read_text(encoding="utf-8")
    assert desktop.icon is None
