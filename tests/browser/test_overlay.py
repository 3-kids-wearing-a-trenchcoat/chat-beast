"""The whole way from a bot's event to the image that's really shown."""

import base64
import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Page, expect

from conftest import Program, run_program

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


def opacity(page: Page, x: int, y: int) -> int:
    """How opaque the page is at a point, from 0 (the stream shows through) to 255."""
    screenshot = base64.b64encode(page.screenshot(omit_background=True)).decode()
    alpha: int = page.evaluate(
        """async ([screenshot, x, y]) => {
            const image = new Image();
            image.src = `data:image/png;base64,${screenshot}`;
            await image.decode();
            const context = new OffscreenCanvas(image.width, image.height).getContext("2d");
            context.drawImage(image, 0, 0);
            return context.getImageData(x, y, 1, 1).data[3];
        }""",
        [screenshot, x, y],
    )
    return alpha


def test_the_stream_shows_through_around_the_beast(page: Page) -> None:
    expect_image(page, "neutral.svg")
    assert opacity(page, 330, 335) == 255  # The middle of its face.
    assert opacity(page, 262, 262) == 0  # Beside its ear.
    assert opacity(page, 5, 5) == 0


@pytest.fixture
def widescreen_page(chromium_page: Page) -> Iterator[Page]:
    before = chromium_page.viewport_size
    assert before
    chromium_page.set_viewport_size({"width": 1600, "height": 900})
    yield chromium_page
    chromium_page.set_viewport_size(before)


@pytest.mark.parametrize(
    ("placement", "box"),
    [
        ((50, 100, 100), {"x": 1150, "y": 450, "width": 450, "height": 450}),
        ((50, 0, 0), {"x": 0, "y": 0, "width": 450, "height": 450}),
        ((20, 50, 100), {"x": 710, "y": 720, "width": 180, "height": 180}),
        ((100, 50, 100), {"x": 350, "y": 0, "width": 900, "height": 900}),
    ],
)
def test_the_beast_stands_where_its_placement_says(
    widescreen_page: Page, folder: Path, placement: tuple[int, int, int], box: dict[str, int]
) -> None:
    file = folder / "beast.json"
    data: Any = json.loads(file.read_text(encoding="utf-8"))
    names = ("height_percent", "x_percent", "y_percent")
    data["placement"] = dict(zip(names, placement, strict=True))
    file.write_text(json.dumps(data), encoding="utf-8")
    with run_program(folder) as program:
        widescreen_page.goto(f"{program.address}/beast")
        expect_image(widescreen_page, "neutral.svg")
        assert widescreen_page.locator("#beast img").bounding_box() == pytest.approx(box, abs=1)


def test_the_overlay_reconnects_after_a_restart(chromium_page: Page, folder: Path) -> None:
    with run_program(folder) as program:
        chromium_page.goto(f"{program.address}/beast")
        program.dummy_bot("event", *ANGER)
        expect_image(chromium_page, "angry.svg")
    expect_image(chromium_page, "angry.svg")  # The last picture stays meanwhile.
    with run_program(folder, program.port):
        expect_image(chromium_page, "neutral.svg")


def use_vote_mode(folder: Path, emotes_last_seconds: float) -> Path:
    """Edit the config, which is all it takes to change modes."""
    file = folder / "beast.json"
    data: Any = json.loads(file.read_text(encoding="utf-8"))
    data["traits"]["mood"]["mode"] = {"type": "vote", "minimum_seconds": 0}
    emotes = next(trigger for trigger in data["triggers"] if trigger["type"] == "emotes")
    emotes["lasts_seconds"] = emotes_last_seconds
    file.write_text(json.dumps(data), encoding="utf-8")
    return folder


class TestVoteMode:
    @pytest.fixture
    def folder(self, folder: Path) -> Path:
        return use_vote_mode(folder, emotes_last_seconds=60)

    def test_the_right_mood_wins(self, page: Page, program: Program) -> None:
        def emote(user: str, name: str) -> None:
            program.dummy_bot("event", "kind=chat", f"user={user}", f"emotes={name}")

        emote("Ann", "PogChamp")
        emote("Bob", "SeemsGood")
        emote("Cat", "BabyRage")
        expect_image(page, "happy.svg")
        emote("Ann", "SwiftRage")  # Replaces Ann's vote, so angry now leads by 2 to 1.
        expect_image(page, "angry.svg")


class TestVoteModeWithShortVotes:
    @pytest.fixture
    def folder(self, folder: Path) -> Path:
        return use_vote_mode(folder, emotes_last_seconds=0.5)

    def test_the_default_mood_returns_when_all_votes_expire(
        self, page: Page, program: Program
    ) -> None:
        program.dummy_bot("event", "kind=chat", "user=Ann", "emotes=PogChamp")
        program.wait_for_log("mood changed: neutral -> happy")
        program.wait_for_log("mood changed: happy -> neutral")
        expect_image(page, "neutral.svg")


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
