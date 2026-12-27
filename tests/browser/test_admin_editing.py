"""Editing the beast in the admin GUI, used in Chromium."""

import re
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Locator, Page, expect

from conftest import Program, saved_beast

pytestmark = pytest.mark.browser

SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="9" height="9"/>'
CAT = {"name": "cat.svg", "mimeType": "image/svg+xml", "buffer": SVG + b"</svg>"}
BROKEN = {"name": "broken.svg", "mimeType": "image/svg+xml", "buffer": SVG}


def saved(folder: Path) -> Any:
    return saved_beast(folder)


def moods(folder: Path) -> list[str]:
    names: list[str] = saved(folder)["traits"]["mood"]["values"]
    return names


def choose_image(page: Page, image: Any) -> None:
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Choose an image").click()
    with page.expect_response(re.compile("/upload/")):
        chooser.value.set_files(image)


@pytest.fixture
def admin(chromium_page: Page, program: Program) -> Page:
    chromium_page.set_viewport_size({"width": 1200, "height": 900})
    chromium_page.goto(f"{program.address}/admin")
    expect(chromium_page.get_by_text("Mood: neutral")).to_be_visible()
    return chromium_page


class TestMoods:
    @pytest.fixture
    def admin(self, admin: Page) -> Page:
        admin.get_by_role("tab", name="Moods").click()
        return admin

    @pytest.fixture
    def form(self, admin: Page) -> Locator:
        return admin.get_by_role("dialog").first

    def test_adding_one_with_an_image(self, admin: Page, form: Locator, folder: Path) -> None:
        admin.get_by_role("button", name="Add mood").click()
        form.get_by_label("Name").fill("Curious")
        form.get_by_role("button", name="Save").click()
        expect(form).to_contain_text("Choose an image.")
        choose_image(admin, CAT)
        form.get_by_role("button", name="Save").click()
        expect(form).to_be_hidden()
        card = admin.get_by_role("button", name="Curious")
        expect(card.locator("img")).to_have_attribute("src", "/images/cat-1.svg")
        assert card.locator("img").evaluate("image => image.naturalWidth") == 40
        assert moods(folder)[-1] == "Curious"

    def test_an_image_that_cannot_be_shown_is_refused(
        self, admin: Page, form: Locator, folder: Path
    ) -> None:
        admin.get_by_role("button", name="happy").click()
        choose_image(admin, BROKEN)
        expect(form).to_contain_text("This image can't be shown.")
        form.get_by_role("button", name="Save").click()
        expect(form).to_be_visible()
        choose_image(admin, CAT)
        expect(form).not_to_contain_text("This image can't be shown.")
        form.get_by_role("button", name="Save").click()
        expect(form).to_be_hidden()
        assert [file.name for file in (folder / "images").glob("*-1.*")] == ["cat-1.svg"]

    def test_renaming_the_current_mood_keeps_it_and_undo_brings_the_name_back(
        self, admin: Page, form: Locator, program: Program, folder: Path
    ) -> None:
        program.dummy_bot("event", "kind=redeem", "user=Ann", "reward=Make it angry")
        expect(admin.get_by_text("Mood: angry")).to_be_visible()
        admin.get_by_role("button", name="angry").click()
        form.get_by_label("Name").fill("happy")
        form.get_by_role("button", name="Save").click()
        expect(form).to_contain_text('There\'s already one called "happy".')
        form.get_by_label("Name").fill("furious")
        form.get_by_role("button", name="Save").click()
        expect(admin.get_by_text("Mood: furious")).to_be_visible()
        admin.get_by_role("button", name="Undo").click()
        expect(admin.get_by_text("Mood: angry")).to_be_visible()
        expect(admin.get_by_role("button", name="Undo")).to_be_disabled()
        assert "angry" in moods(folder)

    def test_deleting_one_that_triggers_use_asks_what_to_do(
        self, admin: Page, form: Locator, folder: Path
    ) -> None:
        def delete_angry() -> Locator:
            admin.get_by_role("button", name="angry").click()
            form.get_by_role("button", name="Delete").click()
            question = admin.get_by_role("dialog").filter(has_text="These use it")
            expect(question).to_contain_text('Trigger in "Emotes": Chat: BabyRage, Chat: SwiftRage')
            expect(question).to_contain_text('Trigger in "Redeems": Redeem: Make it angry')
            return question

        def redeems() -> Any:
            return saved(folder)["traits"]["mood"]["groups"][1]["triggers"]

        delete_angry().get_by_role("button", name="Delete mood").click()
        expect(admin.get_by_text('Last change: Deleted "angry"')).to_be_visible()
        assert "angry" not in moods(folder)
        assert redeems()[0]["value"] == "neutral"
        admin.get_by_role("button", name="Undo").click()
        expect(admin.get_by_text("Nothing to undo")).to_be_visible()

        question = delete_angry()
        question.get_by_text("Delete them too").click()
        question.get_by_role("button", name="Delete mood").click()
        expect(admin.get_by_text('Last change: Deleted "angry"')).to_be_visible()
        assert len(redeems()) == 1

    def test_the_default_mood_has_no_delete_button(self, admin: Page, form: Locator) -> None:
        admin.get_by_role("button", name="neutral").click()
        expect(form.get_by_role("button", name="Save")).to_be_visible()
        expect(form.get_by_role("button", name="Delete")).to_have_count(0)


class TestPosition:
    @pytest.fixture
    def admin(self, admin: Page) -> Page:
        admin.get_by_role("tab", name="Position").click()
        expect(self.beast(admin)).to_be_visible()
        return admin

    def beast(self, admin: Page) -> Locator:
        return admin.frame_locator(".stage iframe").locator("#beast img")

    def test_dragging_applies_on_release(self, admin: Page, folder: Path) -> None:
        stage = admin.locator(".stage").bounding_box()
        before = self.beast(admin).bounding_box()
        assert stage and before
        admin.mouse.move(before["x"] + 20, before["y"] + 20)
        admin.mouse.down()
        admin.mouse.move(before["x"] - 80, before["y"] - 30, steps=5)
        admin.mouse.move(stage["x"] - 50, before["y"] - 30, steps=5)
        moved = self.beast(admin).bounding_box()
        assert moved
        assert moved["x"] == pytest.approx(stage["x"], abs=2)
        assert moved["y"] == pytest.approx(before["y"] - 50, abs=2)
        assert saved(folder)["placement"]["x_percent"] == 100
        admin.mouse.up()
        expect(admin.get_by_text("Last change: Moved or resized the beast")).to_be_visible()
        placement = saved(folder)["placement"]
        assert placement["x_percent"] == 0
        assert 0 < placement["y_percent"] < 100

    def test_buttons_and_keyboard_place_it_too(self, admin: Page, folder: Path) -> None:
        admin.get_by_role("group", name="Beast").get_by_role("button", name="Top left").click()
        expect(admin.get_by_text("Last change: Moved or resized the beast")).to_be_visible()
        placement = {"height_percent": 35, "x_percent": 0, "y_percent": 0}
        assert saved(folder)["placement"] == placement
        size = admin.get_by_role("group", name="Beast").get_by_role("slider", name="Size")
        size.press("ArrowRight")  # Undone right away below, before the page has refreshed.
        expect(admin.get_by_text("Size: 36% of the height")).to_be_visible()
        admin.get_by_role("button", name="Undo").click()
        expect(admin.get_by_text("Size: 35% of the height")).to_be_visible()
        assert saved(folder)["placement"] == placement
