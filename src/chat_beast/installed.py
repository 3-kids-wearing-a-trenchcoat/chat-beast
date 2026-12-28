"""Runs Chat Beast as installed on Windows: with a tray icon, and without a console (ADR 0046)."""

import argparse
import logging
import webbrowser
from collections.abc import Sequence
from logging.handlers import RotatingFileHandler
from pathlib import Path

from platformdirs import user_data_path, user_documents_path

from chat_beast import windows
from chat_beast.adapters.mix_it_up import DEVELOPER_API
from chat_beast.app import Program, beast_in, set_up_logging
from chat_beast.config import BEAST_FILE, DEFAULT_PORT, AppSettingsStore, ConfigError
from chat_beast.core.editing import EditError
from chat_beast.server import PortTaken, next_free

LOG_FILE = "chat-beast.log"
MAX_LOG_BYTES = 1_000_000

logger = logging.getLogger(__name__)


class FolderProblem(Exception):
    """The folder with the saved data can't be used."""


def main(arguments: Sequence[str] | None = None) -> int:
    """Run Chat Beast until it's stopped. Returns the exit code."""
    options = _parse(arguments)
    if not windows.is_first():
        # Usually the Start menu was used to get to the admin GUI.
        port = options.port or windows.last_port() or DEFAULT_PORT
        webbrowser.open(f"http://localhost:{port}/admin")
        return 0
    try:
        folder = _folder(options.folder or windows.chosen_folder())
        new_port = False
        try:
            program = _program(folder, options)
        except PortTaken as error:
            logger.warning("Can't start: %s", error)
            if options.port:
                raise
            if not _change_port(folder, error):
                return 1
            new_port = True
            program = _program(folder, options)
        windows.remember_port(program.port)
        with windows.tray_icon(lambda: _open_admin(program), program.quit):
            if new_port:
                _open_admin(program, "?tab=Setup")  # It shows what has to be updated.
            elif program.settings.open_admin and not options.no_browser:
                _open_admin(program)  # It already listens, so the page waits until it's ready.
            program.run()
    except (ConfigError, EditError, FolderProblem, PortTaken) as error:
        logger.error("Can't start: %s", error)
        windows.show_error(f"Chat Beast can't start.\n\n{error}")
        return 1
    except Exception as error:
        logger.exception("Stopped by an unexpected error")
        windows.show_error(f"Chat Beast stopped because of an unexpected error.\n\n{error!r}")
        return 1
    logger.info("Chat Beast has stopped")
    return 0


def _parse(arguments: Sequence[str] | None) -> argparse.Namespace:
    """The options are for development. Streamers choose the folder in the installer."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--port", type=int)
    parser.add_argument("--mix-it-up", default=DEVELOPER_API)
    parser.add_argument("--no-browser", action="store_true")
    return parser.parse_args(arguments)


def _program(folder: Path, options: argparse.Namespace) -> Program:
    return Program(
        beast_in(folder), options.port, options.mix_it_up, saved_in=folder, installed=True
    )


def _change_port(folder: Path, problem: PortTaken) -> bool:
    """Ask whether to use another port from now on, as the Setup tab can't be opened (ADR 0048)."""
    free = next_free(problem.port)
    if not windows.ask(
        f"{problem} Chat Beast needs it.\n\nShould Chat Beast use port {free} from now on? Then "
        "you have to update the address in OBS and in Mix It Up. The page that opens shows how.\n\n"
        "If you choose No, nothing changes and Chat Beast closes. You can close the other program, "
        "or restart your computer, and start Chat Beast again."
    ):
        return False
    AppSettingsStore(folder).change_port(free)
    return True


def _folder(chosen: Path | None) -> Path:
    """The folder for everything that's saved, which also gets the log from now on."""
    if chosen:
        chosen = _follow_documents(chosen)
    folder = chosen or user_data_path("chat-beast", appauthor=False)
    if chosen is None:
        folder.mkdir(parents=True, exist_ok=True)
    elif not folder.is_dir():
        # A new beast here would look as if the streamer's own one was lost.
        raise FolderProblem(
            f"The folder with your beast isn't there anymore:\n{folder}\n\nIf you moved it, move "
            "it back, or run the Chat Beast installer again and choose its new place."
        )
    try:
        log = RotatingFileHandler(
            folder / LOG_FILE, maxBytes=MAX_LOG_BYTES, backupCount=1, encoding="utf-8"
        )
    except OSError as error:
        raise FolderProblem(
            f"Chat Beast can't save anything in this folder:\n{folder}\n\n{error.strerror}\n\nRun "
            "the Chat Beast installer again to choose another one."
        ) from error
    set_up_logging(log)
    return folder


def _follow_documents(chosen: Path) -> Path:
    """Windows moves the user's documents when they turn on OneDrive's backup, and the beast with
    them. This finds it there."""
    moved = user_documents_path() / chosen.name
    if chosen.is_dir() or not (moved / "beast" / BEAST_FILE).is_file():
        return chosen
    windows.remember_folder(moved)
    return moved


def _open_admin(program: Program, query: str = "") -> None:
    webbrowser.open(f"{program.address}/admin{query}")
