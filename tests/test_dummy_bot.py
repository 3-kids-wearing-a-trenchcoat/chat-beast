import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

DUMMY_BOT = Path(__file__).parents[1] / "tools" / "dummy_bot.py"


class Accept(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        body = json.dumps({"status": "accepted"}).encode()
        self.send_response(202)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


def test_it_prints_names_that_the_output_encoding_lacks() -> None:
    """On Windows, output to a file or another program often uses an old encoding."""
    with HTTPServer(("localhost", 0), Accept) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        command = [sys.executable, str(DUMMY_BOT), "--port", str(server.server_port)]
        done = subprocess.run(
            [*command, "event", "kind=follow", "user=Zoë 🐸"],
            env={**os.environ, "PYTHONIOENCODING": "cp1252"},
            capture_output=True,
            encoding="cp1252",
            timeout=20,
            check=False,
        )
        server.shutdown()
    assert done.stderr == ""
    assert "Zoë \\U0001f438" in done.stdout
