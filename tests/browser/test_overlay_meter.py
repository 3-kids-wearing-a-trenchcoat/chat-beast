"""The vote meter on the overlay, and its settings in the admin GUI, used in Chromium."""

import json
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Locator, Page, expect

from conftest import Program

pytestmark = pytest.mark.browser


def read(folder: Path) -> Any:
    return json.loads((folder / "beast.json").read_text(encoding="utf-8"))


@pytest.fixture
def folder(folder: Path) -> Path:
    data = read(folder)
    data["traits"]["mood"]["groups"][2]["mode"]["minimum_seconds"] = 0
    (folder / "beast.json").write_text(json.dumps(data), encoding="utf-8")
    return folder


def emote(program: Program, user: str, name: str) -> None:
    program.dummy_bot("event", "kind=chat", f"user={user}", f"emotes={name}")


def expect_bars(meter: Locator, *bars: str) -> None:
    """The bars from top to bottom, as "value votes"."""
    expect(meter.locator(".bar")).to_have_count(len(bars))
    for order, bar in enumerate(bars):
        value, votes = bar.rsplit(" ", 1)
        row = meter.locator(".bar").filter(has=meter.page.get_by_text(value, exact=True))
        expect(row.locator(".votes")).to_have_text(votes)
        expect(row).to_have_css("order", str(order))


def test_it_follows_the_votes(page: Page, program: Program) -> None:
    meter = page.locator(".meter")
    expect(meter).to_be_hidden()
    emote(program, "Ann", "PogChamp")
    emote(program, "Bob", "SeemsGood")
    emote(program, "Cat", "BabyRage")
    expect(meter).to_be_visible()
    expect_bars(meter, "happy 2", "angry 1")
    expect(meter.locator(".current .value")).to_have_text("happy")
    emote(program, "Ann", "BabyRage")
    expect_bars(meter, "angry 2", "happy 1")
    expect(meter.locator(".current .value")).to_have_text("angry")
    box, size = meter.bounding_box(), page.viewport_size
    assert box and size
    assert box["x"] == pytest.approx(0, abs=1)
    assert box["y"] + box["height"] == pytest.approx(size["height"], abs=1)
    assert box["width"] == pytest.approx(size["width"] * 0.2, abs=1)


class TestAdmin:
    @pytest.fixture
    def admin(self, chromium_page: Page, program: Program) -> Page:
        chromium_page.set_viewport_size({"width": 1200, "height": 1000})
        chromium_page.goto(f"{program.address}/admin")
        expect(chromium_page.get_by_text("Mood: neutral")).to_be_visible()
        return chromium_page

    def test_when_it_shows(self, admin: Page, program: Program, folder: Path) -> None:
        def open_group() -> Locator:
            admin.get_by_role("group", name="Emotes").locator(".title").click()
            return admin.get_by_role("dialog")

        admin.get_by_role("tab", name="Triggers").click()
        form = open_group()
        votes = form.get_by_label("Votes it takes to appear")
        votes.fill("0")
        form.get_by_role("button", name="Save").click()
        expect(form.get_by_text("1 or more")).to_be_visible()
        votes.fill("3")
        form.get_by_role("button", name="Save").click()
        expect(admin.get_by_text('Last change: Changed the group "Emotes"')).to_be_visible()
        expect(form).to_be_hidden()
        assert read(folder)["traits"]["mood"]["groups"][2]["mode"]["meter"]["minimum_votes"] == 3
        form = open_group()
        form.get_by_role("radio", name="Never").click()
        expect(votes).to_be_hidden()
        form.get_by_role("button", name="Save").click()
        expect(form).to_be_hidden()
        admin.get_by_role("tab", name="Position").click()
        expect(admin.get_by_role("group", name="Beast")).to_be_visible()
        expect(admin.get_by_role("group", name="Vote meter")).to_have_count(0)
        admin.get_by_role("button", name="Undo").click()
        expect(admin.get_by_role("group", name="Vote meter")).to_be_visible()

    def test_a_trigger_can_leave_it_hidden(self, admin: Page, folder: Path) -> None:
        admin.get_by_role("tab", name="Triggers").click()
        admin.get_by_role(
            "button", name="Raid of 10+ viewers → surprised for 5 s", exact=True
        ).click()
        form = admin.get_by_role("dialog").first
        switch = form.get_by_role("switch", name="Its votes make the vote meter appear")
        expect(form.get_by_role("button", name="Save")).to_be_visible()
        expect(switch).to_be_hidden()
        form.get_by_role("button", name="Cancel").click()
        expect(form).to_be_hidden()
        emotes = admin.locator(".sentence").filter(has_text="7 emotes or words")
        emotes.click()
        switch.click()
        form.get_by_role("button", name="Save").click()
        expect(admin.get_by_text("Last change: Changed a trigger")).to_be_visible()
        assert (
            read(folder)["traits"]["mood"]["groups"][2]["triggers"][0]["brings_up_meter"] is False
        )
        emotes.click()
        expect(switch).not_to_be_checked()

    def test_placing_it_even_while_votes_come_in(
        self, admin: Page, program: Program, folder: Path
    ) -> None:
        admin.get_by_role("tab", name="Position").click()
        meter = admin.frame_locator(".stage iframe").locator(".meter")
        expect(meter).to_contain_text("Example")
        before, stage = meter.bounding_box(), admin.locator(".stage").bounding_box()
        assert before and stage
        admin.mouse.move(before["x"] + 20, before["y"] + 10)
        admin.mouse.down()
        admin.mouse.move(before["x"] + 220, before["y"] - 90, steps=5)
        emote(program, "Ann", "PogChamp")
        expect(meter).to_contain_text("happy")
        moved = meter.bounding_box()
        assert moved
        assert moved["x"] == pytest.approx(before["x"] + 200, abs=3)
        admin.mouse.up()
        expect(admin.get_by_text("Last change: Moved or resized the vote meter")).to_be_visible()
        data = read(folder)
        assert 0 < data["traits"]["mood"]["meter_placement"]["x_percent"] < 100
        assert data["placement"]["x_percent"] == 100

        controls = admin.get_by_role("group", name="Vote meter")
        controls.get_by_role("button", name="Top right").click()
        controls.get_by_role("slider", name="Size").press("ArrowRight")
        expect(controls.get_by_text("Size: 21% of the width")).to_be_visible()
        placement = {"width_percent": 21, "x_percent": 100, "y_percent": 0}
        expect(meter).to_have_css("--width", "21")
        expect(meter).to_have_css("--x", "100")
        assert read(folder)["traits"]["mood"]["meter_placement"] == placement
