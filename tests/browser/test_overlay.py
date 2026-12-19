"""The whole way from a bot's event to the image that's really shown."""

import re

import pytest
from playwright.sync_api import Page, expect

from conftest import Program

pytestmark = pytest.mark.browser

ANGER = ("kind=redeem", "user=Ann", "reward=Make it angry")


def expect_image(page: Page, name: str) -> None:
    image = page.locator("#beast img")
    expect(image).to_have_count(1)
    expect(image).to_have_attribute("src", re.compile(f"/{name}$"))
    assert image.evaluate("image => image.naturalWidth") > 0


def test_an_event_changes_the_image_without_a_reload(page: Page, program: Program) -> None:
    expect_image(page, "neutral.svg")
    page.evaluate("window.notReloaded = true")
    assert program.dummy_bot("event", *ANGER).startswith("accepted")
    expect_image(page, "angry.svg")
    assert page.evaluate("window.notReloaded") is True
    program.wait_for_log("mood changed: neutral -> angry")


def test_untidy_data_does_no_harm(page: Page, program: Program) -> None:
    replies = program.dummy_bot("untidy", "--seconds", "0")
    assert replies.count("accepted: ") == 8
    assert replies.count("rejected: ") == 4
    program.dummy_bot("event", *ANGER)
    expect_image(page, "angry.svg")


def test_chat_spam_ends_with_the_beast_still_working(page: Page, program: Program) -> None:
    replies = program.dummy_bot("emote-spam", "--chatters", "50", "--seconds", "0")
    assert replies.count("accepted: ") == 150
    program.dummy_bot("event", *ANGER)
    expect_image(page, "angry.svg")


def test_another_website_cannot_send_events(chromium_page: Page, program: Program) -> None:
    # Chromium blocks websites from loading things from localhost, but not from redirecting to it.
    website = "https://website.example/"
    event = f"{program.address}/event?kind=redeem&reward=Make+it+angry"
    chromium_page.route(website, lambda route: route.fulfill(content_type="text/html", body="Hi"))
    chromium_page.goto(website)
    with chromium_page.expect_navigation(url=event, timeout=10_000) as sent:
        chromium_page.evaluate("url => { location.href = url }", event)
    assert sent.value.status == 403
    chromium_page.goto(f"{program.address}/beast")
    expect_image(chromium_page, "neutral.svg")
