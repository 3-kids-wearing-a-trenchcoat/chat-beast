"""An event changes the image that's really shown."""

import re
from urllib.parse import urlencode
from urllib.request import urlopen

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.browser


def send(address: str, **fields: str) -> None:
    with urlopen(f"{address}/event?{urlencode(fields)}") as response:
        assert response.status == 202


def expect_image(page: Page, name: str) -> None:
    image = page.locator("#beast img")
    expect(image).to_have_count(1)
    expect(image).to_have_attribute("src", re.compile(f"/{name}$"))
    assert image.evaluate("image => image.naturalWidth") > 0


def test_an_event_changes_the_image_without_a_reload(page: Page, address: str) -> None:
    expect_image(page, "neutral.svg")
    page.evaluate("window.notReloaded = true")
    send(address, kind="redeem", user="Ann", reward="Make it angry")
    expect_image(page, "angry.svg")
    assert page.evaluate("window.notReloaded") is True


def test_another_website_cannot_send_events(chromium_page: Page, address: str) -> None:
    # Chromium blocks websites from loading things from localhost, but not from redirecting to it.
    website = "https://website.example/"
    event = f"{address}/event?kind=redeem&reward=Make+it+angry"
    chromium_page.route(website, lambda route: route.fulfill(content_type="text/html", body="Hi"))
    chromium_page.goto(website)
    with chromium_page.expect_navigation(url=event, timeout=10_000) as sent:
        chromium_page.evaluate("url => { location.href = url }", event)
    assert sent.value.status == 403
    chromium_page.goto(f"{address}/beast")
    expect_image(chromium_page, "neutral.svg")
