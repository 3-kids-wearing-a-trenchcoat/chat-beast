"""Takes the pictures of the admin page for the streamer docs.

    python tools/take_screenshots.py

Run it after a change to how the admin page looks, and check the pictures before committing them.
It uses a temporary copy of the sample beast on a free port, so your own beast isn't touched and
nothing personal is in the pictures. The pictures of other programs (OBS, Mix It Up, the
installer) are taken by hand.
"""

import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

from chat_beast.config import copy_sample

PICTURES = Path(__file__).parents[1] / "docs" / "images" / "quickstart"
NO_MIX_IT_UP = "http://localhost:1"  # Nothing listens here.


@contextmanager
def running_sample() -> Iterator[str]:
    """Run Chat Beast with the sample beast, and give its address."""
    with tempfile.TemporaryDirectory(prefix="chat-beast-") as temporary:
        folder = Path(temporary) / "beast"
        copy_sample(folder)
        log = Path(temporary) / "log.txt"
        command = [sys.executable, "-m", "chat_beast", "--beast", str(folder), "--port", "0"]
        command += ["--mix-it-up", NO_MIX_IT_UP]
        environment = {**os.environ, "TMPDIR": temporary}
        with (
            log.open("w", encoding="utf-8") as output,
            subprocess.Popen(command, stderr=output, env=environment) as process,
        ):
            try:
                yield address(process, log)
            finally:
                process.terminate()


def address(process: subprocess.Popen[bytes], log: Path) -> str:
    """Wait until the program says where it runs."""
    while process.poll() is None:
        if found := re.search(r"(http://localhost:\d+)/admin", log.read_text(encoding="utf-8")):
            return found[1]
    raise RuntimeError(f"Chat Beast didn't start:\n{log.read_text(encoding='utf-8')}")


def live(page: Page, admin: str) -> None:
    """The Live tab, just after a click on an emote's button."""
    page.goto(f"{admin}?tab=Live")
    page.get_by_role("button", name="Chat: PogChamp").click()
    expect(page.get_by_text("Mood: happy")).to_be_visible()
    page.mouse.move(0, 0)
    page.wait_for_timeout(1500)  # The beast changes its image, and the button's ripple ends.
    page.screenshot(path=PICTURES / "live.png")


def setup(page: Page, admin: str) -> None:
    """The line in the Setup tab that connects chat."""
    page.goto(f"{admin}?tab=Setup")
    line = page.locator(".connection").filter(has_text="Chat Message Received")
    line.evaluate("line => line.style.padding = '16px'")  # So the text doesn't touch the edge.
    line.screenshot(path=PICTURES / "setup-chat.png")


def trigger(page: Page, admin: str) -> None:
    """The form of a new trigger, filled in for an emote."""
    page.goto(f"{admin}?tab=Triggers")
    page.get_by_role("button", name="Add trigger").click()
    form = page.get_by_role("dialog")
    for field, choice in (("When", "Emotes or words are used in chat"), ("Mood", "happy")):
        form.get_by_role("combobox", name=field, exact=True).click()
        page.get_by_role("option", name=choice, exact=True).click()
    form.get_by_label("Emote or word", exact=True).fill("LUL")
    form.get_by_label("For", exact=True).fill("1")
    page.mouse.move(0, 0)
    page.wait_for_timeout(1000)
    form.locator(".form").screenshot(path=PICTURES / "trigger.png")


def main() -> None:
    PICTURES.mkdir(parents=True, exist_ok=True)
    with running_sample() as program, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1180, "height": 760}, color_scheme="light")
        for picture in (live, setup, trigger):
            picture(page, f"{program}/admin")
            print(f"Took {picture.__name__}")
        browser.close()


if __name__ == "__main__":
    main()
