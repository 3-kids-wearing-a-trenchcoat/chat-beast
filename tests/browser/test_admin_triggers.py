"""The Triggers tab of the admin GUI, used in Chromium."""

import time
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Locator, Page, expect

from conftest import Program, saved_beast

pytestmark = pytest.mark.browser

RAID = "Raid of 10+ viewers → surprised for 5 s"
ANGRY = 'Redeem "Make it angry" → angry for 2 min'
SLEEP = 'Redeem "Put it to sleep" → sleepy for 2 min'
EMOTES = "7 emotes → happy, angry, sleepy, sad, confused for 30 s"


def saved(folder: Path) -> Any:
    return saved_beast(folder)["triggers"]


def rows(admin: Page, group: str) -> Locator:
    return admin.get_by_role("group", name=group).locator(".sentence")


def grip(admin: Page, sentence: str) -> Locator:
    return admin.get_by_role("button", name=f"Move {sentence}")


def choose(admin: Page, form: Locator, label: str, option: str) -> None:
    form.get_by_role("combobox", name=label).click()
    admin.get_by_role("option", name=option, exact=True).click()


def drag(admin: Page, sentence: str, target: Locator, below: bool = False) -> None:
    start = grip(admin, sentence).bounding_box()
    assert start
    x = start["x"] + start["width"] / 2
    admin.mouse.move(x, start["y"] + start["height"] / 2)
    admin.mouse.down()
    admin.mouse.move(x, start["y"] + start["height"] / 2 + 8, steps=3)
    for _ in range(2):  # The rows make room during the drag, so the target can move.
        end = target.bounding_box()
        assert end
        admin.mouse.move(x, end["y"] + end["height"] * (0.8 if below else 0.2), steps=15)
        admin.wait_for_timeout(200)  # The rows slide.
    admin.mouse.up()


@pytest.fixture
def admin(chromium_page: Page, program: Program) -> Page:
    chromium_page.set_viewport_size({"width": 1200, "height": 900})
    chromium_page.goto(f"{program.address}/admin")
    chromium_page.get_by_role("tab", name="Triggers").click()
    expect(rows(chromium_page, "Overrides")).to_have_text([RAID])
    expect(rows(chromium_page, "High priority")).to_have_text([ANGRY, SLEEP])
    expect(rows(chromium_page, "Low priority")).to_have_text([EMOTES])
    return chromium_page


@pytest.fixture
def form(admin: Page) -> Locator:
    return admin.get_by_role("dialog").first


def test_adding_one_changes_the_running_beast(
    admin: Page, form: Locator, program: Program, folder: Path
) -> None:
    admin.get_by_role("button", name="Add trigger").click()
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text("Give the name of the reward.")
    form.get_by_label("Name of the reward").fill("Hug it")
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text("Choose a mood.")
    choose(admin, form, "Change the mood to", "happy")
    form.get_by_label("For", exact=True).fill("0")
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text("more than 0")
    form.get_by_label("For", exact=True).fill("1.5")
    form.get_by_role("button", name="Save").click()
    expect(form).to_be_hidden()
    hug = 'Redeem "Hug it" → happy for 90 s'
    expect(rows(admin, "High priority")).to_have_text([hug, ANGRY, SLEEP])
    assert saved(folder)[1]["reward"] == "Hug it"
    program.dummy_bot("event", "kind=redeem", "user=Ann", "reward=Hug it")
    expect(admin.get_by_text("Mood: happy")).to_be_visible()


def test_an_emote_trigger_starts_with_low_priority(
    admin: Page, form: Locator, folder: Path
) -> None:
    admin.get_by_role("button", name="Add trigger").click()
    choose(admin, form, "When", "Emotes are used in chat")
    expect(form.get_by_label("Name of the reward")).to_be_hidden()
    form.get_by_label("Emote", exact=True).fill("LUL")
    choose(admin, form, "Mood", "happy")
    form.get_by_role("button", name="Save").click()
    expect(rows(admin, "Low priority")).to_have_text(["Emote LUL → happy for 2 min", EMOTES])
    assert saved(folder)[3]["emotes"] == {"LUL": "happy"}


def test_changing_the_emotes(admin: Page, form: Locator, folder: Path) -> None:
    admin.get_by_role("button", name=EMOTES, exact=True).click()
    form.get_by_role("button", name="Remove emote").first.click()
    expect(form.get_by_label("Emote", exact=True)).to_have_count(6)
    form.get_by_label("Emote", exact=True).first.fill("BabyRage")
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text('"BabyRage" is listed twice.')
    form.get_by_label("Emote", exact=True).first.fill("Kappa")
    form.get_by_role("button", name="Save").click()
    expect(form).to_be_hidden()
    assert list(saved(folder)[3]["emotes"].items())[:2] == [
        ("Kappa", "happy"),
        ("BabyRage", "angry"),
    ]


def test_turning_a_request_into_an_override(admin: Page, form: Locator, folder: Path) -> None:
    admin.get_by_role("button", name=EMOTES, exact=True).click()
    choose(admin, form, "As", "Override")
    form.get_by_role("button", name="Save").click()
    expect(rows(admin, "Overrides")).to_have_text([EMOTES, RAID])
    expect(admin.get_by_text("Any single chatter can set this off")).to_be_visible()
    assert "priority" not in saved(folder)[0]


def test_duplicating_warns_that_the_lower_one_never_counts(admin: Page, form: Locator) -> None:
    admin.get_by_role("button", name=ANGRY, exact=True).click()
    form.get_by_role("button", name="Duplicate").click()
    copy = admin.get_by_role("dialog").filter(has_text="Add a trigger")
    expect(copy.get_by_label("Name of the reward")).to_have_value("Make it angry")
    copy.get_by_role("button", name="Save").click()
    expect(rows(admin, "High priority")).to_have_text([ANGRY, ANGRY, SLEEP])
    expect(admin.get_by_text("This never counts: trigger 2 reacts")).to_have_count(1)


def test_deleting_and_undo(admin: Page, form: Locator, folder: Path) -> None:
    admin.get_by_role("button", name=ANGRY, exact=True).click()
    form.get_by_role("button", name="Delete").click()
    expect(rows(admin, "High priority")).to_have_text([SLEEP])
    assert len(saved(folder)) == 3
    admin.get_by_role("button", name="Undo").click()
    expect(rows(admin, "High priority")).to_have_text([ANGRY, SLEEP])


def test_dragging_changes_the_rank_and_the_priority(admin: Page, folder: Path) -> None:
    drag(admin, SLEEP, rows(admin, "High priority").first)
    expect(admin.get_by_text("Last change: Moved a trigger")).to_be_visible()
    expect(rows(admin, "High priority")).to_have_text([SLEEP, ANGRY])
    assert [trigger.get("reward") for trigger in saved(folder)[1:3]] == [
        "Put it to sleep",
        "Make it angry",
    ]
    drag(admin, ANGRY, rows(admin, "Low priority").first, below=True)
    expect(rows(admin, "High priority")).to_have_text([SLEEP])
    expect(admin.get_by_role("group", name="Low priority").locator(".ranked")).to_have_count(2)

    def priority() -> str:
        found = (trigger for trigger in saved(folder) if trigger.get("reward") == "Make it angry")
        return str(next(found)["priority"])

    # The browser moves the row before the server has saved it.
    deadline = time.monotonic() + 5
    while priority() != "low" and time.monotonic() < deadline:
        time.sleep(0.05)
    assert priority() == "low"


def test_a_request_cannot_be_dragged_into_the_overrides(admin: Page, folder: Path) -> None:
    before = saved(folder)
    drag(admin, SLEEP, rows(admin, "Overrides").first)
    expect(rows(admin, "Overrides")).to_have_text([RAID])
    assert all(trigger.get("action") != "override" for trigger in saved(folder)[1:])
    assert len(saved(folder)) == len(before)


def test_the_arrow_keys_move_a_trigger_and_keep_the_focus(admin: Page, folder: Path) -> None:
    grip(admin, ANGRY).press("ArrowDown")
    expect(rows(admin, "High priority")).to_have_text([SLEEP, ANGRY])
    expect(grip(admin, ANGRY)).to_be_focused()
    admin.keyboard.press("ArrowDown")
    expect(rows(admin, "Low priority")).to_have_text([ANGRY, EMOTES])
    expect(grip(admin, ANGRY)).to_be_focused()
    admin.keyboard.press("ArrowUp")
    expect(rows(admin, "High priority")).to_have_text([SLEEP, ANGRY])


def test_a_form_refuses_to_change_a_trigger_that_is_gone(
    admin: Page, form: Locator, program: Program
) -> None:
    admin.get_by_role("button", name=ANGRY, exact=True).click()
    assert admin.context.browser
    other = admin.context.browser.new_page()
    try:
        other.goto(f"{program.address}/admin")
        other.get_by_role("tab", name="Triggers").click()
        other.get_by_role("button", name=ANGRY, exact=True).click()
        other.get_by_role("dialog").get_by_role("button", name="Delete").click()
        expect(rows(other, "High priority")).to_have_text([SLEEP])
    finally:
        other.close()
    form.get_by_label("Name of the reward").fill("Changed")
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text("changed or deleted meanwhile")
