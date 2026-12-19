"""Runs the real program and opens its overlay in Chromium."""

import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Page, sync_playwright

from chat_beast.config import copy_sample


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """A copy of the sample beast. Tests may change it before they ask for the address."""
    folder = tmp_path / "beast"
    copy_sample(folder)
    return folder


@pytest.fixture
def address(folder: Path) -> Iterator[str]:
    """The address of a running Chat Beast, on a free port."""
    command = [sys.executable, "-m", "chat_beast", "--beast", str(folder), "--port", "0"]
    with subprocess.Popen(command, stderr=subprocess.PIPE, text=True) as program:
        try:
            assert program.stderr
            for line in program.stderr:
                if found := re.search(r"(http://localhost:\d+)/beast", line):
                    yield found[1]
                    break
            else:
                pytest.fail("Chat Beast didn't start")
        finally:
            program.terminate()


@pytest.fixture(scope="module")  # Not longer: it keeps an event loop running meanwhile.
def chromium_page() -> Iterator[Page]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser.new_page(viewport={"width": 400, "height": 400})
        browser.close()


@pytest.fixture
def page(chromium_page: Page, address: str) -> Page:
    """The overlay."""
    chromium_page.goto(f"{address}/beast")
    return chromium_page
