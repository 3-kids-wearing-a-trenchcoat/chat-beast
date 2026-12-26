"""Connects the parts and starts Chat Beast."""

import argparse
import contextlib
import errno
import logging
import socket
import sys
from collections.abc import Sequence
from pathlib import Path

import uvicorn
from platformdirs import user_data_path

from chat_beast.adapters.dummy import DummyAdapter
from chat_beast.adapters.mix_it_up import DEVELOPER_API, MixItUp
from chat_beast.config import IMAGES_FOLDER, BeastStore, ConfigError, copy_sample, load_beast
from chat_beast.core.beast import Beast
from chat_beast.gui import add_admin
from chat_beast.server import CommandRunner, Runner, create_app

DEFAULT_PORT = 8420

logger = logging.getLogger(__name__)


def main(arguments: Sequence[str] | None = None) -> int:
    """Run Chat Beast until it's stopped. Returns the exit code."""
    options = _parse(arguments)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # It logs every request.
    try:
        folder = options.beast or _default_folder()
        settings = load_beast(folder)
        sockets = _listen(options.port)
    except (ConfigError, PortTaken) as error:
        print(f"Chat Beast can't start. {error}", file=sys.stderr)
        return 1

    address = f"http://localhost:{sockets[0].getsockname()[1]}"
    logger.info("Using the beast in %s", folder)
    logger.info(
        "Add this to OBS as a Browser Source, as large as your stream (such as 1920 x 1080): "
        "%s/beast",
        address,
    )
    logger.info("Open this in your browser to manage it: %s/admin", address)
    mix_it_up = MixItUp(address, options.mix_it_up)
    commands = CommandRunner(mix_it_up)
    runner = Runner(Beast(settings), outputs=[DummyAdapter().send], run_command=commands.run)
    app = create_app(folder / IMAGES_FOLDER, runner, mix_it_up.receive)
    add_admin(app, BeastStore(settings, folder, runner.apply), runner, address, mix_it_up, commands)
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", timeout_graceful_shutdown=3))
    with contextlib.suppress(KeyboardInterrupt):
        server.run(sockets=sockets)
    return 0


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


def _default_folder() -> Path:
    """The beast in the user's app data folder. The first time, that's a copy of the sample."""
    folder = user_data_path("chat-beast", appauthor=False) / "beast"
    if not folder.exists():
        folder.parent.mkdir(parents=True, exist_ok=True)
        copy_sample(folder)
    return folder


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
        raise PortTaken(
            f"Port {port} can't be used ({error.strerror}). Is Chat Beast already running? "
            "Otherwise, choose another port with --port."
        ) from error
    return sockets
