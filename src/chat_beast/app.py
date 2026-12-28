"""Connects the parts and starts Chat Beast."""

import argparse
import contextlib
import logging
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import uvicorn
from platformdirs import user_data_path

from chat_beast import __version__
from chat_beast.adapters.dummy import DummyAdapter
from chat_beast.adapters.mix_it_up import DEVELOPER_API, MixItUp
from chat_beast.config import (
    IMAGES_FOLDER,
    AppSettings,
    AppSettingsStore,
    BeastStore,
    ConfigError,
    Packs,
    copy_sample,
    load_beast,
)
from chat_beast.core.beast import Beast
from chat_beast.core.editing import EditError
from chat_beast.gui import add_admin
from chat_beast.server import CommandRunner, PortTaken, Runner, create_app, listen, why_not

BACKUPS_FOLDER = "Backups"

logger = logging.getLogger(__name__)


def main(arguments: Sequence[str] | None = None) -> int:
    """Run Chat Beast from a console until it's stopped. Returns the exit code."""
    options = _parse(arguments)
    set_up_logging()
    try:
        if options.beast:
            program = Program(options.beast, options.port, options.mix_it_up)
        else:
            data = user_data_path("chat-beast", appauthor=False)
            program = Program(beast_in(data), options.port, options.mix_it_up, saved_in=data)
    except ConfigError as error:
        print(f"Chat Beast can't start. {error}", file=sys.stderr)
        return 1
    except PortTaken as error:
        advice = "Is Chat Beast already running? Otherwise, choose another port with --port."
        print(f"Chat Beast can't start. {error} {advice}", file=sys.stderr)
        return 1
    program.run()
    return 0


def set_up_logging(handler: logging.Handler | None = None) -> None:
    """Log to the console, or with this handler."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s: %(message)s",
        handlers=[handler] if handler else None,
        force=handler is not None,
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)  # It logs every request.


class Program:
    """Chat Beast with all its parts connected, listening on its port and ready to run.

    A `ConfigError` or `PortTaken` says why it can't start.
    """

    version = __version__

    def __init__(
        self,
        beast: Path,
        port: int | None = None,
        mix_it_up_address: str = DEVELOPER_API,
        saved_in: Path | None = None,
        installed: bool = False,
    ) -> None:
        """`saved_in` is the folder for everything that's saved, if the beast's own folder is inside
        it. Without a port, it's the one in the app settings."""
        self.folder = saved_in or beast
        self.installed = installed
        settings = load_beast(beast)
        self._app_settings = AppSettingsStore(self.folder)
        self._sockets = listen(self.settings.port if port is None else port)
        self.port: int = self._sockets[0].getsockname()[1]
        self.address = f"http://localhost:{self.port}"
        mix_it_up = MixItUp(self.address, mix_it_up_address)
        commands = CommandRunner(mix_it_up)
        runner = Runner(Beast(settings), outputs=[DummyAdapter().send], run_command=commands.run)
        store = BeastStore(settings, beast, runner.apply)
        packs = Packs(store, beast, self.folder / BACKUPS_FOLDER)
        app = create_app(
            beast / IMAGES_FOLDER, runner, mix_it_up.receive, lambda: packs.opened_images
        )
        add_admin(app, store, runner, self.address, mix_it_up, commands, packs, self)
        # Without a log config of its own, uvicorn logs like everything else.
        config = uvicorn.Config(
            app, log_config=None, log_level="warning", timeout_graceful_shutdown=3
        )
        self._server = uvicorn.Server(config)

    def run(self) -> None:
        """Run until `quit` is called or Ctrl+C is pressed."""
        logger.info("Chat Beast %s, using the beast in %s", self.version, self.folder)
        logger.info(
            "Add this to OBS as a Browser Source, as large as your stream (such as 1920 x 1080): "
            "%s/beast",
            self.address,
        )
        logger.info("Open this in your browser to manage it: %s/admin", self.address)
        with contextlib.suppress(KeyboardInterrupt):
            self._server.run(sockets=self._sockets)

    def quit(self) -> None:
        """Stop soon. Any thread may call this."""
        self._server.should_exit = True

    @property
    def settings(self) -> AppSettings:
        return self._app_settings.settings

    def change_port(self, port: int) -> None:
        """Use another port from the next start on."""
        if port != self.port and (problem := why_not(port)):
            raise EditError(problem)
        self._app_settings.change_port(port)

    def addresses_updated(self) -> None:
        """OBS and the bot have the new port."""
        self._app_settings.change(old_port=None)

    def set_other_platforms(self, other: bool) -> None:
        self._app_settings.change(other_platforms=other)

    def set_open_admin(self, opens: bool) -> None:
        self._app_settings.change(open_admin=opens)

    def open_folder(self) -> None:
        """Show the folder with the saved data in the system's file manager."""
        if sys.platform == "win32":
            os.startfile(self.folder)
        else:
            subprocess.Popen(["xdg-open", self.folder])


def beast_in(folder: Path) -> Path:
    """The beast's own folder inside this one. The first time, that's a copy of the sample."""
    beast = folder / "beast"
    if not beast.exists():
        folder.mkdir(parents=True, exist_ok=True)
        copy_sample(beast)
    return beast


def _parse(arguments: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="chat-beast", description="An on-stream mascot that your chat controls together."
    )
    parser.add_argument("--beast", type=Path, metavar="FOLDER", help="use the beast in this folder")
    parser.add_argument(
        "--port", type=int, help="the local port (default: the one chosen in the Setup tab)"
    )
    parser.add_argument(
        "--mix-it-up",
        default=DEVELOPER_API,
        metavar="ADDRESS",
        help="where Mix It Up's Developer API is, for testing (default: %(default)s)",
    )
    return parser.parse_args(arguments)
