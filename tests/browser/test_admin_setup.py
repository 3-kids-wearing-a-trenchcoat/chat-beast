"""The Setup tab of the admin GUI, used in Chromium."""

import json
import socket
from pathlib import Path

import pytest
from playwright.sync_api import Locator, Page, expect

from chat_beast import __version__
from chat_beast.config import AppSettingsStore
from conftest import Program, run_program

pytestmark = pytest.mark.browser

NOTHING = "Nothing received since the beast was started"
OTHER_PLATFORMS = "I also stream on platforms other than Twitch"


@pytest.fixture
def setup(chromium_page: Page, program: Program) -> Page:
    chromium_page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    chromium_page.goto(f"{program.address}/admin")
    chromium_page.get_by_role("tab", name="Setup").click()
    return chromium_page


def event(setup: Page, command: str) -> Locator:
    """The line of the event that Mix It Up calls this, in this group."""
    name = setup.get_by_text(f"In Mix It Up: {command}", exact=True)
    return setup.locator(".connection").filter(has=name)


def copied(setup: Page) -> str:
    text: str = setup.evaluate("navigator.clipboard.readText()")
    return text


def test_the_overlays_address_can_be_copied(setup: Page, program: Program) -> None:
    setup.get_by_role("button", name="Copy", exact=True).click()
    expect(setup.get_by_text("Copied")).to_be_visible()
    assert copied(setup) == f"{program.address}/beast"


def test_events_that_fire_triggers_come_first(setup: Page) -> None:
    groups = setup.locator(".connections")
    expect(setup.get_by_text("Your triggers need these")).to_be_visible()
    expect(groups).to_have_count(2)
    titles = [
        [line.split("\n")[0] for line in group.locator(".connection").all_inner_texts()]
        for group in groups.all()
    ]
    assert titles == [
        ["Chat messages", "Channel point redeems", "Raids"],
        [
            "Cheers",
            "Follows",
            "New subs",
            "Renewed subs",
            "Gifted subs",
            "Mass gifted subs",
            "Donations",
        ],
    ]


def test_an_event_arrives_through_its_own_url(setup: Page, program: Program) -> None:
    follow = event(setup, "Twitch → Twitch Channel Followed")
    expect(follow).to_contain_text(NOTHING)
    follow.get_by_role("button", name="Copy URL").click()
    expect(setup.get_by_text("Copied")).to_be_visible()
    url = copied(setup)
    assert url.startswith(f"{program.address}/event?kind=follow&")

    assert setup.request.get(url).status == 202
    expect(follow).to_contain_text("Last received: ")
    expect(event(setup, "Twitch → Twitch Channel Subscribed")).to_contain_text(NOTHING)


def test_simulated_events_do_not_count(setup: Page) -> None:
    setup.get_by_role("tab", name="Live").click()
    setup.get_by_role("button", name="Redeem: Make it angry").click()
    expect(setup.get_by_text("Test · Redeem: Make it angry")).to_be_visible()
    setup.get_by_role("tab", name="Setup").click()
    expect(event(setup, "Twitch → Twitch Channel Points Redeemed")).to_contain_text(NOTHING)


def test_a_file_can_be_downloaded(setup: Page, program: Program, tmp_path: Path) -> None:
    with setup.expect_download() as download:
        event(setup, "Twitch → Twitch Channel Raided").get_by_role(
            "button", name="Download"
        ).click()
    assert download.value.suggested_filename == "Chat Beast - Twitch Channel Raided.miucommand"
    download.value.save_as(tmp_path / "file")
    [action] = json.loads((tmp_path / "file").read_text())["Actions"]
    assert action["Url"].startswith(f"{program.address}/event?kind=raid&")


def test_other_platforms_get_the_generic_events(setup: Page, program: Program) -> None:
    warning = setup.get_by_text("have both arrived").locator("visible=true")
    expect(event(setup, "Generic → Channel Raided")).to_have_count(0)
    setup.request.get(f"{program.address}/event?kind=follow&label=twitch-follow")
    setup.get_by_role("switch", name=OTHER_PLATFORMS).click()
    expect(event(setup, "Generic → Channel Raided")).to_be_visible()
    expect(event(setup, "Twitch → Twitch Channel Raided")).to_have_count(0)
    expect(event(setup, "Twitch → Twitch Channel Points Redeemed")).to_be_visible()
    expect(setup.get_by_text("remove those commands in Mix It Up")).to_be_visible()
    expect(event(setup, "Generic → Channel Followed")).to_contain_text(NOTHING)
    expect(warning).to_have_count(0)

    setup.request.get(f"{program.address}/event?kind=follow&label=generic-follow")
    expect(event(setup, "Generic → Channel Followed")).to_contain_text("Last received: ")
    expect(warning).to_have_count(1)

    setup.reload()
    setup.get_by_role("tab", name="Setup").click()
    expect(setup.get_by_role("switch", name=OTHER_PLATFORMS)).to_be_checked()


def test_a_donation_without_its_currency_says_so(setup: Page, program: Program) -> None:
    setup.request.get(
        f"{program.address}/event?kind=donation&amount=12.34&unit=$donationcurrency&label=donation"
    )
    setup.get_by_role("tab", name="Live").click()
    expect(setup.locator(".event").first).to_contain_text(
        "Donation: 12.34 (the currency is missing)"
    )


def test_the_version_and_the_folder_are_shown(setup: Page, folder: Path) -> None:
    expect(setup.get_by_text(__version__, exact=True)).to_be_visible()
    expect(setup.get_by_text(str(folder), exact=True)).to_be_visible()


def test_the_program_can_be_quit(setup: Page, program: Program) -> None:
    button = setup.get_by_role("button", name="Quit Chat Beast")
    button.click()
    setup.get_by_role("button", name="Keep it running").click()
    expect(setup.get_by_text("Quit Chat Beast?")).to_have_count(0)

    button.click()
    setup.get_by_role("button", name="Quit", exact=True).click()
    expect(setup.get_by_text("Chat Beast has stopped")).to_be_visible()
    program.wait_for_exit()
    expect(setup.get_by_text("Chat Beast has stopped")).to_be_visible()
    expect(setup.get_by_text("Connection lost.")).to_be_hidden()


def free_port() -> int:
    with socket.create_server(("127.0.0.1", 0)) as listening:
        port: int = listening.getsockname()[1]
        return port


def test_the_port_can_be_changed(chromium_page: Page, folder: Path) -> None:
    old, new = free_port(), free_port()
    AppSettingsStore(folder).change(port=old)
    notice = chromium_page.get_by_role("group", name="The port changed")
    done = chromium_page.get_by_role("button", name="I've updated them")
    with run_program(folder, port=None) as program:
        assert program.port == str(old)
        chromium_page.goto(f"{program.address}/admin?tab=Setup")
        field = chromium_page.get_by_role("spinbutton", name="Port")
        change = chromium_page.get_by_role("button", name="Change port")
        expect(field).to_have_value(str(old))
        field.fill("80")
        change.click()
        expect(chromium_page.get_by_text("Choose a port from 1024 to 65535.")).to_be_visible()
        expect(notice).to_have_count(0)

        field.fill(str(new))
        change.click()
        expect(chromium_page.get_by_text("Choose a port from")).to_have_count(0)
        expect(notice).to_contain_text(f"The port changed from {old} to {new}")
        expect(notice).to_contain_text("Quit Chat Beast and start it again")
        expect(notice).to_contain_text(f"http://localhost:{new}/beast")
        expect(done).to_have_count(0)

    with run_program(folder, port=None) as program:
        assert program.port == str(new)
        chromium_page.goto(f"{program.address}/admin?tab=Setup")
        expect(notice).to_contain_text(f"change {old} to {new}")
        expect(notice).not_to_contain_text("start it again")
        done.click()
        expect(notice).to_have_count(0)
    assert AppSettingsStore(folder).settings.old_port is None


def test_the_other_platforms_are_remembered(chromium_page: Page, folder: Path) -> None:
    switch = chromium_page.get_by_role("switch", name=OTHER_PLATFORMS)
    for before in (False, True):
        with run_program(folder) as program:
            chromium_page.goto(f"{program.address}/admin?tab=Setup")
            expect(switch).to_be_checked(checked=before)
            switch.click()
            expect(switch).to_be_checked(checked=not before)
            expect(event(chromium_page, "Generic → Channel Raided")).to_have_count(int(not before))
    assert AppSettingsStore(folder).settings.other_platforms is False


def test_only_the_installed_program_opens_the_page_by_itself(setup: Page) -> None:
    expect(setup.get_by_role("button", name="Change port")).to_be_visible()
    expect(setup.get_by_text("Open this page when Chat Beast starts")).to_have_count(0)
