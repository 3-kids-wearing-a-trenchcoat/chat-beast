"""Connects the parts and starts Chat Beast."""

import argparse
import contextlib
import errno
import logging
import os
import socket
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import uvicorn
from platformdirs import user_data_path

from chat_beast import __version__
from chat_beast.adapters.dummy import DummyAdapter
from chat_beast.adapters.mix_it_up import DEVELOPER_API, MixItUp
from chat_beast.config import IMAGES_FOLDER, BeastStore, ConfigError, copy_sample, load_beast
from chat_beast.core.beast import Beast
from chat_beast.gui import add_admin
from chat_beast.server import CommandRunner, Runner, create_app

DEFAULT_PORT = 8420

logger = logging.getLogger(__name__)


def main(arguments: Sequence[str] | None = None) -> int:
    """Run Chat Beast from a console until it's stopped. Returns the exit code."""
    options = _parse(arguments)
    set_up_logging()
    try:
        folder = options.beast or beast_in(user_data_path("chat-beast", appauthor=False))
        program = Program(folder, options.port, options.mix_it_up)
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
        port: int = DEFAULT_PORT,
        mix_it_up_address: str = DEVELOPER_API,
        saved_in: Path | None = None,
    ) -> None:
        """`saved_in` is the folder the streamer chose, if the beast's own folder is inside it."""
        self.folder = saved_in or beast
        settings = load_beast(beast)
        self._sockets = _listen(port)
        self.address = f"http://localhost:{self._sockets[0].getsockname()[1]}"
        mix_it_up = MixItUp(self.address, mix_it_up_address)
        commands = CommandRunner(mix_it_up)
        runner = Runner(Beast(settings), outputs=[DummyAdapter().send], run_command=commands.run)
        app = create_app(beast / IMAGES_FOLDER, runner, mix_it_up.receive)
        store = BeastStore(settings, beast, runner.apply)
        add_admin(app, store, runner, self.address, mix_it_up, commands, self)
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
        "--port", type=int, default=DEFAULT_PORT, help="the local port (default: %(default)s)"
    )
    parser.add_argument(
        "--mix-it-up",
        default=DEVELOPER_API,
        metavar="ADDRESS",
        help="where Mix It Up's Developer API is, for testing (default: %(default)s)",
    )
    return parser.parse_args(arguments)


class PortTaken(Exception):
    """Another program uses the port."""


def _listen(port: int) -> list[socket.socket]:
    """Listen on localhost only, for both IPv4 and IPv6: "localhost" can mean either."""
    try:
        sockets = [socket.create_server(("127.0.0.1", port))]
        port = sockets[0].getsockname()[1]
        try:
            sockets.append(socket.create_server(("::1", port), family=socket.AF_INET6))
        except OSError as error:
            if error.errno == errno.EADDRINUSE:
                sockets[0].close()
                raise
            logger.info("IPv6 isn't available, so only IPv4 is used")
    except OSError as error:
        in_use = error.errno == errno.EADDRINUSE
        reason = "another program already uses it" if in_use else error.strerror
        raise PortTaken(f"Port {port} can't be used: {reason}.") from error
    return sockets
