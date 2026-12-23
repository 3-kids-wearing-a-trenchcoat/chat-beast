"""The admin GUI, used in Chromium."""

import re

import pytest
from playwright.sync_api import Page, expect

from conftest import Program

pytestmark = pytest.mark.browser


@pytest.fixture
def admin(chromium_page: Page, program: Program) -> Page:
    chromium_page.goto(f"{program.address}/admin")
    expect(chromium_page.get_by_text("Mood: neutral")).to_be_visible()
    return chromium_page


def expect_preview(admin: Page, name: str) -> None:
    image = admin.frame_locator("iframe").locator("#beast img")
    expect(image).to_have_attribute("src", re.compile(f"/{name}$"))


def test_simulated_events_act_on_the_real_beast(admin: Page, program: Program) -> None:
    expect_preview(admin, "neutral.svg")
    admin.get_by_role("button", name="Redeem: Make it angry").click()
    program.wait_for_log("mood changed: neutral -> angry")
    expect(admin.get_by_text("Mood: angry")).to_be_visible()
    expect_preview(admin, "angry.svg")
    event = admin.locator(".event").first
    expect(event).to_contain_text("Test · Redeem: Make it angry")
    expect(event).to_contain_text("Trigger 2: angry for 2 min (high priority)")


def test_the_preview_is_a_close_up_or_the_whole_screen(admin: Page) -> None:
    preview = admin.locator("iframe")
    beast = admin.frame_locator("iframe").locator("#beast img")

    def share_of_the_preview() -> float:
        expect_preview(admin, "neutral.svg")
        whole, part = preview.bounding_box(), beast.bounding_box()
        assert whole and part
        return part["height"] / whole["height"]

    assert share_of_the_preview() == pytest.approx(1, abs=0.03)
    admin.get_by_role("switch", name="Show the whole screen").click()
    expect(preview).to_have_attribute("src", "/beast")
    assert share_of_the_preview() == pytest.approx(0.35, abs=0.03)


def test_back_to_default_clears_what_chat_asked_for(admin: Page, program: Program) -> None:
    program.dummy_bot("event", "kind=redeem", "user=Ann", "reward=Make it angry")
    expect(admin.get_by_text("Mood: angry")).to_be_visible()
    admin.get_by_role("button", name="Back to default").click()
    expect(admin.get_by_text("Mood: neutral")).to_be_visible()
    program.wait_for_log("mood changed: angry -> neutral")


def test_received_events_are_listed_as_plain_text(admin: Page, program: Program) -> None:
    newest = admin.locator(".event").first
    program.dummy_bot("event", "kind=redeem", "user=<b>Ann</b>", "reward=<img src=x>")
    expect(newest).to_contain_text("Redeem: <img src=x> by <b>Ann</b>")
    expect(newest).to_contain_text("No trigger fired")
    program.dummy_bot("event", "user=Bob")
    expect(newest).to_contain_text("Rejected: kind is missing")


def test_chat_that_fires_nothing_is_shown_on_request(admin: Page, program: Program) -> None:
    newest = admin.locator(".event").first
    program.dummy_bot("event", "kind=chat", "user=Ann", "text=hello")
    program.dummy_bot("event", "kind=follow", "user=Bob")
    program.dummy_bot("event", "kind=chat", "user=Cat", "text=hi there")
    expect(newest).to_contain_text("Follow by Bob")
    admin.get_by_role("switch", name="Show chat messages").click()
    expect(newest).to_contain_text("Chat: hi there by Cat")


def test_another_website_cannot_open_the_admin_gui(admin: Page, program: Program) -> None:
    website = "https://website.example/"
    admin.route(website, lambda route: route.fulfill(content_type="text/html", body="Hi"))
    admin.goto(website)
    with admin.expect_navigation(url=re.compile("/admin"), timeout=10_000) as opened:
        admin.evaluate("url => { location.href = url }", f"{program.address}/admin/")
    assert opened.value.status == 403
