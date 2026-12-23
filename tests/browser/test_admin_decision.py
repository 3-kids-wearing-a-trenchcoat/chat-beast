"""The Decision mode tab of the admin GUI, used in Chromium."""

import json
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Locator, Page, expect

from conftest import Program

pytestmark = pytest.mark.browser


def saved(folder: Path) -> Any:
    data = json.loads((folder / "beast.json").read_text(encoding="utf-8"))
    return data["traits"]["mood"]["mode"]


def make_angry(admin: Page, program: Program) -> None:
    program.dummy_bot("event", "kind=redeem", "user=Ann", "reward=Make it angry")
    expect(admin.get_by_text("Mood: angry")).to_be_visible()


@pytest.fixture
def admin(chromium_page: Page, program: Program) -> Page:
    chromium_page.set_viewport_size({"width": 1200, "height": 900})
    chromium_page.goto(f"{program.address}/admin")
    chromium_page.get_by_role("tab", name="Decision mode").click()
    expect(chromium_page.get_by_role("radio", name="Instant")).to_be_checked()
    return chromium_page


@pytest.fixture
def save(admin: Page) -> Locator:
    return admin.get_by_role("button", name="Save")


@pytest.fixture
def question(admin: Page) -> Locator:
    return admin.get_by_role("dialog").filter(has_text="Switch to the vote mode?")


def test_other_settings_are_saved_without_asking_and_keep_requests(
    admin: Page, save: Locator, program: Program, folder: Path
) -> None:
    make_angry(admin, program)
    expect(save).to_be_disabled()
    admin.get_by_label("Keep each mood for at least").fill("")
    save.click()
    expect(admin.get_by_text("Give how long each mood is kept, 0 or more.")).to_be_visible()
    admin.get_by_label("Keep each mood for at least").fill("5")
    save.click()
    expect(admin.get_by_text("Last change: Changed the instant mode")).to_be_visible()
    expect(save).to_be_disabled()
    expect(admin.get_by_text("Mood: angry")).to_be_visible()
    assert saved(folder) == {"type": "instant", "minimum_seconds": 5}


def test_switching_asks_first_and_drops_requests(
    admin: Page, save: Locator, question: Locator, program: Program, folder: Path
) -> None:
    make_angry(admin, program)
    margin = admin.get_by_label("Lead needed")
    expect(margin).to_be_hidden()
    admin.get_by_role("radio", name="Vote").click()
    margin.fill("20")
    save.click()
    expect(question).to_contain_text("Undo can't bring that back.")
    question.get_by_role("button", name="Keep the current mode").click()
    expect(question).to_be_hidden()
    expect(admin.get_by_text("Mood: angry")).to_be_visible()
    assert saved(folder)["type"] == "instant"

    save.click()
    question.get_by_role("button", name="Switch to vote").click()
    expect(admin.get_by_text("Last change: Switched to the vote mode")).to_be_visible()
    expect(admin.get_by_text("Mood: neutral")).to_be_visible()
    assert saved(folder) == {"type": "vote", "minimum_seconds": 3, "margin_percent": 20}


def test_cancel_and_undo_show_the_saved_mode_again(
    admin: Page, save: Locator, question: Locator
) -> None:
    instant = admin.get_by_role("radio", name="Instant")
    admin.get_by_role("radio", name="Vote").click()
    admin.get_by_role("button", name="Cancel").click()
    expect(instant).to_be_checked()
    expect(save).to_be_disabled()
    admin.get_by_role("radio", name="Vote").click()
    save.click()
    question.get_by_role("button", name="Switch to vote").click()
    expect(admin.get_by_text("Last change: Switched to the vote mode")).to_be_visible()
    admin.get_by_role("button", name="Undo").click()
    expect(instant).to_be_checked()
    expect(save).to_be_disabled()
