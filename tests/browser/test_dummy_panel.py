"""The dummy bot's control panel, with its buttons clicked in Chromium."""

import re
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from playwright.sync_api import Page, expect

from conftest import DUMMY_BOT, Program

pytestmark = pytest.mark.browser


@contextmanager
def run_panel(beast_port: str) -> Iterator[str]:
    """Run the panel on a free port, and give its address."""
    script = DUMMY_BOT.with_name("dummy_panel.py")
    command = [sys.executable, str(script), "--port", beast_port, "--panel-port", "0"]
    with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as process:
        try:
            assert process.stdout
            found = re.search(r"http://localhost:\d+", process.stdout.readline())
            assert found
            yield found[0]
        finally:
            process.terminate()


@pytest.fixture
def panel(chromium_page: Page, program: Program) -> Iterator[Page]:
    with run_panel(program.port) as address:
        chromium_page.goto(address)
        yield chromium_page


def test_buttons_send_emotes_and_redeems(panel: Page, program: Program) -> None:
    panel.get_by_role("button", name="PogChamp").click()
    program.wait_for_log("mood changed: neutral -> happy")
    panel.get_by_role("button", name="Make it angry").click()
    program.wait_for_log("mood changed: happy -> angry")
    expect(panel.locator("#log .accepted")).to_have_count(2)


def test_a_big_raid_surprises_the_beast(panel: Page, program: Program) -> None:
    panel.get_by_role("button", name="Raid: 5 viewers").click()
    panel.get_by_role("button", name="BabyRage").click()
    program.wait_for_log("mood changed: neutral -> angry")
    panel.get_by_role("button", name="Raid: 250 viewers").click()
    program.wait_for_log("mood changed: angry -> surprised")


def test_any_event_can_be_sent_and_the_reply_is_shown(panel: Page) -> None:
    fields = panel.get_by_label("Fields")
    send = panel.get_by_role("button", name="Send")
    newest = panel.locator("#log li").first
    fields.fill("kind=raid\nuser=Zoë 🐸")
    send.click()
    expect(newest).to_have_text("accepted: kind='raid' user='Zoë 🐸'")
    fields.fill("user=Ann")
    send.click()
    expect(newest).to_have_text("rejected: user='Ann' (kind is missing)")
    fields.fill("kind")
    send.click()
    expect(newest).to_contain_text("not sent: 'kind' isn't of the form name=value")


def test_scenarios_run_and_can_be_stopped(panel: Page) -> None:
    log = panel.locator("#log li")
    stop = panel.get_by_role("button", name="Stop")
    panel.get_by_label("Seconds").fill("0")
    panel.get_by_role("button", name="untidy").click()
    expect(log).to_have_count(12)
    expect(stop).to_be_disabled()
    panel.get_by_label("Seconds").fill("600")
    panel.get_by_role("button", name="emote-spam").click()
    stop.click()
    expect(log.first).to_have_text("stopped")
    expect(stop).to_be_disabled()


def test_it_says_when_the_beast_is_not_running(chromium_page: Page) -> None:
    with run_panel(beast_port="1") as address:
        chromium_page.goto(address)
        chromium_page.get_by_role("button", name="PogChamp").click()
        expect(chromium_page.locator("#log li")).to_contain_text("Chat Beast can't be reached")


def test_other_websites_cannot_use_the_panel() -> None:
    with run_panel(beast_port="1") as address:
        for headers in ({"Origin": "https://website.example"}, {}):
            with pytest.raises(HTTPError, match="403"):
                urlopen(Request(address, data=b'{"event": ["kind=chat"]}', headers=headers))
