"""A control panel for the dummy bot: a local web page with buttons that send its fake events.

    python tools/dummy_panel.py

Like the dummy bot, it knows nothing about Chat Beast's code (ADR 0008).
"""

import argparse
import contextlib
import json
import time
from argparse import ArgumentTypeError
from collections.abc import Iterable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.error import URLError

from dummy_bot import EMOTES, OTHER_EVENTS, REWARDS, SCENARIOS, Bot, Step, field, unreachable

PAGE = Path(__file__).with_name("dummy_panel.html")


class Panel(ThreadingHTTPServer):
    def __init__(self, port: int, beast_port: int) -> None:
        super().__init__(("127.0.0.1", port), Handler)
        self.bot = Bot(beast_port)
        self.address = f"http://localhost:{self.server_port}"
        # Without this check, any website could send the beast events through the panel.
        self.allowed_origins = {self.address, f"http://127.0.0.1:{self.server_port}"}
        options = {
            "overlay": f"http://localhost:{beast_port}/beast",
            "emotes": EMOTES,
            "rewards": REWARDS,
            "others": OTHER_EVENTS,
            "scenarios": {name: scenario.__doc__ for name, scenario in SCENARIOS.items()},
        }
        page = PAGE.read_text(encoding="utf-8").replace("{{options}}", json.dumps(options))
        self.page = page.encode()


class Handler(BaseHTTPRequestHandler):
    server: Panel

    def do_GET(self) -> None:
        if self.path != "/":
            self.send_error(404)
            return
        self._start("text/html")
        self.wfile.write(self.server.page)

    def do_POST(self) -> None:
        """Send one event or a scenario, and stream the beast's replies, one per line."""
        if self.headers.get("Origin") not in self.server.allowed_origins:
            self.send_error(403)
            return
        order = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self._start("text/plain")
        with contextlib.suppress(ConnectionError):  # The page hangs up to stop a scenario.
            for line in replies(self.server.bot, order):
                self.wfile.write(f"{line}\n".encode())

    def _start(self, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:
        pass  # The page shows what happens.


def replies(bot: Bot, order: dict[str, Any]) -> Iterator[str]:
    """Send what the page ordered, and describe the beast's reply to each event."""
    try:
        for wait, fields in steps(order):
            time.sleep(wait)
            yield bot.send(fields)[1]
    except ArgumentTypeError as error:
        yield f"not sent: {error}"
    except URLError as error:
        yield unreachable(error)


def steps(order: dict[str, Any]) -> Iterable[Step]:
    if "scenario" in order:
        return SCENARIOS[order["scenario"]](order["chatters"], order["seconds"])
    return [(0, dict(field(text) for text in order["event"]))]


def main() -> None:
    parser = argparse.ArgumentParser(description="A control panel for the dummy bot.")
    parser.add_argument(
        "--port", type=int, default=8420, help="Chat Beast's port (default: %(default)s)"
    )
    parser.add_argument(
        "--panel-port", type=int, default=8421, help="the panel's own port (default: %(default)s)"
    )
    options = parser.parse_args()
    with Panel(options.panel_port, options.port) as panel:
        print(f"Open the panel in a browser: {panel.address}", flush=True)
        with contextlib.suppress(KeyboardInterrupt):
            panel.serve_forever()


if __name__ == "__main__":
    main()
