"""Runs the real program, opens its overlay in Chromium and sends events with the dummy bot."""

import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Page, sync_playwright

from chat_beast.config import copy_sample
from dummy_mix_it_up import DummyMixItUp

NO_MIX_IT_UP = "http://localhost:1"
"""Nothing listens here. The tests must never reach a real Mix It Up."""
DUMMY_BOT = Path(__file__).parents[2] / "tools" / "dummy_bot.py"


class Program:
    """A running Chat Beast."""

    def __init__(self, process: subprocess.Popen[str]) -> None:
        self._log: queue.Queue[str] = queue.Queue()
        self._process = process
        self._reader = threading.Thread(target=self._read_log, args=(process,), daemon=True)
        self._reader.start()
        self.port = self.wait_for_log(r"http://localhost:(\d+)/beast")[1]
        self.address = f"http://localhost:{self.port}"

    def _read_log(self, process: subprocess.Popen[str]) -> None:
        assert process.stderr
        for line in process.stderr:
            self._log.put(line)

    def wait_for_exit(self) -> None:
        self._process.wait(timeout=20)
        self._reader.join(timeout=20)  # It must finish before the log is closed.

    def wait_for_log(self, pattern: str) -> re.Match[str]:
        """Wait for the next line of the log that matches."""
        while True:
            if found := re.search(pattern, self._log.get(timeout=20)):
                return found

    def dummy_bot(self, *arguments: str) -> str:
        """Run the dummy bot and return what it printed."""
        command = [sys.executable, str(DUMMY_BOT), "--port", self.port, *arguments]
        done = subprocess.run(command, capture_output=True, text=True, timeout=20, check=False)
        assert done.stderr == ""
        return done.stdout


def saved_beast(folder: Path) -> Any:
    """What's in the beast's file. Windows can refuse to open it just after it was replaced."""
    for _ in range(20):
        with suppress(PermissionError):
            return json.loads((folder / "beast.json").read_text(encoding="utf-8"))
        time.sleep(0.05)
    raise TimeoutError("The beast's file can't be read.")


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """A copy of the sample beast. Tests that change it must ask for it before the program."""
    folder = tmp_path / "beast"
    copy_sample(folder)
    return folder


@contextmanager
def run_program(
    folder: Path, port: str | None = "0", mix_it_up: str = NO_MIX_IT_UP
) -> Iterator[Program]:
    """Run Chat Beast, by default on a free port. Without one, it's the one in its settings."""
    command = [sys.executable, "-m", "chat_beast", "--beast", str(folder)]
    command += ["--mix-it-up", mix_it_up, *(["--port", port] if port else [])]
    # It's killed at the end, which can leave temporary files behind.
    temporary = dict.fromkeys(("TMPDIR", "TEMP", "TMP"), str(folder.parent))
    environment = {**os.environ, **temporary}
    with subprocess.Popen(command, stderr=subprocess.PIPE, text=True, env=environment) as process:
        try:
            program = Program(process)
            yield program
            process.terminate()
            program.wait_for_exit()
        finally:
            process.terminate()


@pytest.fixture
def mix_it_up() -> Iterator[DummyMixItUp]:
    with DummyMixItUp(port=0).running() as mix_it_up:
        yield mix_it_up


@pytest.fixture
def program(folder: Path, mix_it_up: DummyMixItUp) -> Iterator[Program]:
    with run_program(folder, mix_it_up=mix_it_up.address) as program:
        yield program


@pytest.fixture(scope="module")  # Not longer: it keeps an event loop running meanwhile.
def chromium_page() -> Iterator[Page]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser.new_page(viewport={"width": 400, "height": 400})
        browser.close()


@pytest.fixture
def page(chromium_page: Page, program: Program) -> Page:
    """The overlay."""
    chromium_page.goto(f"{program.address}/beast")
    return chromium_page
