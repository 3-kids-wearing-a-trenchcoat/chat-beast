"""Stands in for Mix It Up's Developer API, to try commands without Windows.

    python tools/dummy_mix_it_up.py

It listens where Mix It Up would, has a few made-up commands, and prints each one that is run, with
the values it gets.
"""

import argparse
import contextlib
import io
import json
import sys
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Self

PORT = 8911
API = "/api/v2/"


def command(number: int, name: str, type: str = "ActionGroup", enabled: bool = True) -> Any:
    """A command as Mix It Up describes it, as far as the beast needs."""
    id = f"00000000-0000-0000-0000-{number:012}"
    return {"ID": id, "Name": name, "Type": type, "IsEnabled": enabled}


class DummyMixItUp(ThreadingHTTPServer):
    def __init__(self, port: int = PORT) -> None:
        super().__init__(("127.0.0.1", port), _Handler)
        self.commands = [
            command(1, "Red lights"),
            command(2, "Lights off"),
            command(3, "Beast reacts", "Chat"),
            command(4, "Turned off", enabled=False),
            command(5, "Chat Message Received", "Event"),
            command(6, "Uptime", "PreMade"),
        ]
        self.runs: list[tuple[str, dict[str, str]]] = []
        """The names of the commands that ran, and the values they got."""

    @property
    def address(self) -> str:
        return f"http://localhost:{self.server_port}"

    @contextlib.contextmanager
    def running(self) -> Iterator[Self]:
        """Run in the background, for tests."""
        with self:
            threading.Thread(target=self.serve_forever, daemon=True).start()
            try:
                yield self
            finally:
                self.shutdown()


class _Handler(BaseHTTPRequestHandler):
    server: DummyMixItUp

    def do_GET(self) -> None:
        path = self.path.partition("?")[0]
        if path == f"{API}status/version":
            self._answer(200, "1.9.6.0")
        elif path == f"{API}commands":
            commands = self.server.commands
            self._answer(200, {"TotalCount": len(commands), "Commands": commands})
        elif found := self._command():
            self._answer(200, {"Command": found})
        else:
            self._answer(404, {"Status": 404})

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        found = self._command()
        if not found:
            self._answer(404, {"Status": 404})
            return
        if found["IsEnabled"]:  # Otherwise, Mix It Up accepts it too, but does nothing.
            self.server.runs.append((found["Name"], body["SpecialIdentifiers"]))
            print(found["Name"], body["SpecialIdentifiers"], flush=True)
        self._answer(200, None)

    def _command(self) -> Any:
        id = self.path.removeprefix(f"{API}commands/")
        return next((found for found in self.server.commands if found["ID"] == id), None)

    def _answer(self, status: int, content: Any) -> None:
        body = b"" if content is None else json.dumps(content).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_: object) -> None:
        """Requests aren't logged, only the commands that run."""


def main() -> None:
    parser = argparse.ArgumentParser(description="Stand in for Mix It Up's Developer API.")
    parser.add_argument("--port", type=int, default=PORT, help="default: %(default)s")
    if isinstance(sys.stdout, io.TextIOWrapper):
        # On Windows, output to a file or another program often uses an old encoding.
        sys.stdout.reconfigure(errors="replace")
    with DummyMixItUp(parser.parse_args().port) as server:
        print(f"Waiting for commands at {server.address}", flush=True)
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()


if __name__ == "__main__":
    main()
