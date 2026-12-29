"""The Triggers tab of the admin GUI, used in Chromium."""

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Locator, Page, expect

from conftest import Program, saved_beast

pytestmark = pytest.mark.browser

RAID = "Raid of 10+ viewers → surprised for 5 s"
ANGRY = 'Redeem "Make it angry" → angry for 2 min'
SLEEP = 'Redeem "Put it to sleep" → sleepy for 2 min'
EMOTES = "7 emotes or words in chat → happy, angry, sleepy, sad, confused for 30 s"


def groups(folder: Path) -> Any:
    return saved_beast(folder)["traits"]["mood"]["groups"]


def saved(folder: Path, group: str) -> Any:
    """The triggers in a group."""
    return next(found["triggers"] for found in groups(folder) if found["name"] == group)


def wait_until(check: Callable[[], bool]) -> None:
    """The browser moves something before the server has saved it."""
    deadline = time.monotonic() + 5
    while not check() and time.monotonic() < deadline:
        time.sleep(0.05)
    assert check()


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
    expect(rows(chromium_page, "Thanks")).to_have_text([RAID])
    expect(rows(chromium_page, "Redeems")).to_have_text([ANGRY, SLEEP])
    expect(rows(chromium_page, "Emotes")).to_have_text([EMOTES])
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
    expect(rows(admin, "Redeems")).to_have_text([hug, ANGRY, SLEEP])
    assert saved(folder, "Redeems")[0]["reward"] == "Hug it"
    program.dummy_bot("event", "kind=redeem", "user=Ann", "reward=Hug it")
    expect(admin.get_by_text("Mood: happy")).to_be_visible()


def test_a_new_trigger_starts_where_others_of_its_kind_are(
    admin: Page, form: Locator, folder: Path
) -> None:
    admin.get_by_role("button", name="Add trigger").click()
    choose(admin, form, "When", "Emotes or words are used in chat")
    expect(form.get_by_label("Name of the reward")).to_be_hidden()
    expect(form.get_by_role("combobox", name="In the group")).to_have_value("Emotes")
    form.get_by_label("Emote or word", exact=True).fill("LUL")
    choose(admin, form, "Mood", "happy")
    form.get_by_role("button", name="Save").click()
    expect(rows(admin, "Emotes")).to_have_text(['"LUL" in chat → happy for 2 min', EMOTES])
    assert saved(folder, "Emotes")[0]["emotes"] == {"LUL": "happy"}


def test_changing_the_emotes(admin: Page, form: Locator, folder: Path) -> None:
    admin.get_by_role("button", name=EMOTES, exact=True).click()
    form.get_by_role("button", name="Remove emote or word").first.click()
    expect(form.get_by_label("Emote or word", exact=True)).to_have_count(6)
    form.get_by_label("Emote or word", exact=True).first.fill("BabyRage")
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text('"BabyRage" is listed twice.')
    form.get_by_label("Emote or word", exact=True).first.fill("Kappa")
    form.get_by_role("button", name="Save").click()
    expect(form).to_be_hidden()
    assert list(saved(folder, "Emotes")[0]["emotes"].items())[:2] == [
        ("Kappa", "happy"),
        ("BabyRage", "angry"),
    ]


def test_ignoring_capital_letters_and_punctuation(
    admin: Page, form: Locator, program: Program, folder: Path
) -> None:
    switch = form.get_by_role("switch", name="Ignore capital letters and punctuation")
    admin.get_by_role("button", name="Add trigger").click()
    expect(switch).to_be_hidden()
    choose(admin, form, "When", "Emotes or words are used in chat")
    expect(switch).not_to_be_checked()
    form.get_by_label("Emote or word", exact=True).fill("angry")
    choose(admin, form, "Mood", "angry")
    switch.click()
    form.get_by_role("button", name="Save").click()
    expect(form).to_be_hidden()
    assert saved(folder, "Emotes")[0]["ignore_case_and_punctuation"] is True
    program.dummy_bot("event", "kind=chat", "user=Ann", "text=so ANGRY!")
    expect(admin.get_by_text("Mood: angry")).to_be_visible()

    admin.get_by_role("button", name='"angry" in chat → angry for 2 min', exact=True).click()
    expect(switch).to_be_checked()
    switch.click()
    form.get_by_role("button", name="Save").click()
    expect(form).to_be_hidden()
    assert "ignore_case_and_punctuation" not in saved(folder, "Emotes")[0]


def test_putting_a_trigger_in_another_group(admin: Page, form: Locator, folder: Path) -> None:
    admin.get_by_role("button", name=EMOTES, exact=True).click()
    choose(admin, form, "In the group", "Thanks")
    form.get_by_role("button", name="Save").click()
    expect(rows(admin, "Thanks")).to_have_text([EMOTES, RAID])
    expect(rows(admin, "Emotes")).to_have_count(0)
    assert (len(saved(folder, "Thanks")), len(saved(folder, "Emotes"))) == (2, 0)


def test_emotes_above_a_vote_get_a_warning(admin: Page) -> None:
    warning = admin.get_by_text("Any single chatter can set this off")
    grip(admin, EMOTES).press("ArrowUp")
    expect(rows(admin, "Redeems")).to_have_text([ANGRY, SLEEP, EMOTES])
    expect(warning).to_be_visible()
    grip(admin, "group Emotes").press("ArrowUp")
    expect(warning).to_be_hidden()


def test_limits_for_amounts(admin: Page, form: Locator, folder: Path) -> None:
    admin.get_by_role("button", name="Add trigger").click()
    choose(admin, form, "When", "Someone cheers Bits")
    choose(admin, form, "Change the mood to", "happy")
    form.get_by_label("Minimum Bits").fill("100")
    form.get_by_label("Maximum Bits").fill("99")
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text("The maximum must be at least as much as the minimum")
    form.get_by_label("Maximum Bits").fill("999")
    form.get_by_role("button", name="Save").click()
    expect(rows(admin, "Thanks")).to_have_text(["Cheer of 100 to 999 Bits → happy for 2 min", RAID])
    assert saved(folder, "Thanks")[0]["maximum_bits"] == 999


def test_any_donation_counts(admin: Page, form: Locator, program: Program, folder: Path) -> None:
    admin.get_by_role("button", name="Add trigger").click()
    choose(admin, form, "When", "Someone donates")
    expect(form.get_by_label("Minimum").filter(visible=True)).to_have_count(0)
    choose(admin, form, "Change the mood to", "happy")
    form.get_by_role("button", name="Save").click()
    expect(rows(admin, "Thanks")).to_have_text(["Any donation → happy for 2 min", RAID])
    assert saved(folder, "Thanks")[0].keys() == {"type", "value", "lasts_seconds"}
    program.dummy_bot("event", "kind=donation", "user=Ann", "amount=0.5")
    expect(admin.get_by_text("Mood: happy")).to_be_visible()


def test_duplicating_warns_that_the_lower_one_never_counts(admin: Page, form: Locator) -> None:
    admin.get_by_role("button", name=ANGRY, exact=True).click()
    form.get_by_role("button", name="Duplicate").click()
    copy = admin.get_by_role("dialog").filter(has_text="Add a trigger")
    expect(copy.get_by_label("Name of the reward")).to_have_value("Make it angry")
    copy.get_by_role("button", name="Save").click()
    expect(rows(admin, "Redeems")).to_have_text([ANGRY, ANGRY, SLEEP])
    expect(admin.get_by_text("This never counts: Redeem")).to_have_count(1)


def test_deleting_and_undo(admin: Page, form: Locator, folder: Path) -> None:
    admin.get_by_role("button", name=ANGRY, exact=True).click()
    form.get_by_role("button", name="Delete").click()
    expect(rows(admin, "Redeems")).to_have_text([SLEEP])
    assert len(saved(folder, "Redeems")) == 1
    admin.get_by_role("button", name="Undo").click()
    expect(rows(admin, "Redeems")).to_have_text([ANGRY, SLEEP])


def test_dragging_a_trigger(admin: Page, folder: Path) -> None:
    def rewards(group: str) -> list[str | None]:
        return [trigger.get("reward") for trigger in saved(folder, group)]

    drag(admin, SLEEP, rows(admin, "Redeems").first)
    expect(admin.get_by_text("Last change: Moved a trigger")).to_be_visible()
    expect(rows(admin, "Redeems")).to_have_text([SLEEP, ANGRY])
    assert rewards("Redeems") == ["Put it to sleep", "Make it angry"]
    drag(admin, ANGRY, rows(admin, "Emotes").first, below=True)
    expect(rows(admin, "Redeems")).to_have_text([SLEEP])
    wait_until(lambda: rewards("Emotes") == [None, "Make it angry"])
    expect(rows(admin, "Emotes")).to_have_text([EMOTES, ANGRY])


def test_dragging_a_group(admin: Page, folder: Path) -> None:
    drag(admin, "group Emotes", grip(admin, "group Thanks"))
    wait_until(lambda: names(folder) == ["Emotes", "Thanks", "Redeems"])
    expect(admin.locator(".group .title .subheading")).to_have_text(["Emotes", "Thanks", "Redeems"])


def names(folder: Path) -> list[str]:
    return [group["name"] for group in groups(folder)]


def test_the_arrow_keys_move_a_group_and_keep_the_focus(admin: Page, folder: Path) -> None:
    title = admin.locator(".group .title .subheading")
    grip(admin, "group Thanks").press("ArrowDown")
    expect(title).to_have_text(["Redeems", "Thanks", "Emotes"])
    expect(grip(admin, "group Thanks")).to_be_focused()
    admin.keyboard.press("ArrowDown")
    expect(title).to_have_text(["Redeems", "Emotes", "Thanks"])
    admin.keyboard.press("ArrowDown")
    assert names(folder) == ["Redeems", "Emotes", "Thanks"]


def test_the_arrow_keys_move_a_trigger_and_keep_the_focus(admin: Page, folder: Path) -> None:
    grip(admin, ANGRY).press("ArrowDown")
    expect(rows(admin, "Redeems")).to_have_text([SLEEP, ANGRY])
    expect(grip(admin, ANGRY)).to_be_focused()
    admin.keyboard.press("ArrowDown")
    expect(rows(admin, "Emotes")).to_have_text([ANGRY, EMOTES])
    expect(grip(admin, ANGRY)).to_be_focused()
    admin.keyboard.press("ArrowUp")
    expect(rows(admin, "Redeems")).to_have_text([SLEEP, ANGRY])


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
        expect(rows(other, "Redeems")).to_have_text([SLEEP])
    finally:
        other.close()
    form.get_by_label("Name of the reward").fill("Changed")
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text("changed or deleted meanwhile")


class TestGroups:
    def open(self, admin: Page, name: str) -> None:
        admin.get_by_role("group", name=name).locator(".title").click()

    def test_adding_one(self, admin: Page, form: Locator, folder: Path) -> None:
        admin.get_by_role("button", name="Add group").click()
        form.get_by_role("button", name="Save").click()
        expect(form).to_contain_text("Give it a name.")
        form.get_by_label("Name", exact=True).fill("thanks")
        form.get_by_role("button", name="Save").click()
        expect(form).to_contain_text("already one called")
        form.get_by_label("Name", exact=True).fill("Movement")
        form.get_by_role("radio", name="Vote").click()
        expect(form.get_by_label("Keep each mood for at least")).to_have_value("3")
        form.get_by_role("radio", name="Take turns").click()
        expect(form.get_by_label("Keep each mood for at least")).to_be_hidden()
        form.get_by_role("button", name="Save").click()
        expect(form).to_be_hidden()
        assert names(folder) == ["Movement", "Thanks", "Redeems", "Emotes"]
        assert groups(folder)[0] == {"name": "Movement", "mode": {"type": "turns"}, "triggers": []}
        drag(admin, SLEEP, admin.get_by_role("group", name="Movement").locator(".rows"))
        expect(rows(admin, "Movement")).to_have_text([SLEEP])
        wait_until(lambda: len(saved(folder, "Movement")) == 1)

    def test_other_settings_are_saved_without_asking_and_keep_requests(
        self, admin: Page, form: Locator, program: Program, folder: Path
    ) -> None:
        program.dummy_bot("event", "kind=redeem", "user=Ann", "reward=Make it angry")
        expect(admin.get_by_text("Mood: angry")).to_be_visible()
        self.open(admin, "Redeems")
        form.get_by_label("Keep each mood for at least").fill("")
        form.get_by_role("button", name="Save").click()
        expect(form).to_contain_text("Give how long each mood is kept, 0 or more.")
        form.get_by_label("Keep each mood for at least").fill("5")
        form.get_by_label("Name", exact=True).fill("Channel points")
        form.get_by_role("button", name="Save").click()
        expect(admin.get_by_text('Changed the group "Channel points"')).to_be_visible()
        expect(admin.get_by_text("Mood: angry")).to_be_visible()
        assert groups(folder)[1]["mode"] == {"type": "replace", "minimum_seconds": 5}

    def test_switching_asks_first_and_drops_requests(
        self, admin: Page, form: Locator, program: Program, folder: Path
    ) -> None:
        program.dummy_bot("event", "kind=redeem", "user=Ann", "reward=Make it angry")
        expect(admin.get_by_text("Mood: angry")).to_be_visible()
        self.open(admin, "Redeems")
        form.get_by_role("radio", name="Interrupt").click()
        form.get_by_role("button", name="Save").click()
        question = admin.get_by_role("dialog").filter(has_text='Switch to "Interrupt"?')
        expect(question).to_contain_text("Undo can't bring that back.")
        question.get_by_role("button", name="Don't switch").click()
        expect(question).to_be_hidden()
        assert groups(folder)[1]["mode"]["type"] == "replace"
        form.get_by_role("button", name="Save").click()
        question.get_by_role("button", name="Switch", exact=True).click()
        expect(admin.get_by_text("Mood: neutral")).to_be_visible()
        expect(form).to_be_hidden()
        assert groups(folder)[1]["mode"]["type"] == "interrupt"

    def test_deleting_one_asks_what_to_do_with_its_triggers(
        self, admin: Page, form: Locator, folder: Path
    ) -> None:
        question = admin.get_by_role("dialog").filter(has_text='Delete "Redeems"?')
        self.open(admin, "Redeems")
        form.get_by_role("button", name="Delete").click()
        expect(question).to_contain_text("It has 2 triggers.")
        choose(admin, question, "The other group", "Emotes")
        question.get_by_role("button", name="Delete group").click()
        expect(rows(admin, "Emotes")).to_have_text([EMOTES, ANGRY, SLEEP])
        assert names(folder) == ["Thanks", "Emotes"]
        admin.get_by_role("button", name="Undo").click()
        expect(rows(admin, "Redeems")).to_have_text([ANGRY, SLEEP])
        self.open(admin, "Redeems")
        form.get_by_role("button", name="Delete").click()
        question.get_by_text("Delete them too").click()
        question.get_by_role("button", name="Delete group").click()
        expect(admin.get_by_role("group", name="Redeems")).to_have_count(0)
        expect(rows(admin, "Emotes")).to_have_text([EMOTES])

    def test_deleting_one_sees_triggers_that_came_meanwhile(
        self, admin: Page, form: Locator, program: Program, folder: Path
    ) -> None:
        grip(admin, EMOTES).press("ArrowUp")
        expect(rows(admin, "Emotes")).to_have_count(0)
        self.open(admin, "Emotes")
        expect(form.get_by_role("button", name="Delete")).to_be_visible()
        assert admin.context.browser
        other = admin.context.browser.new_page()
        try:
            other.goto(f"{program.address}/admin")
            other.get_by_role("button", name="Undo").click()
            expect(other.get_by_text("Nothing to undo")).to_be_visible()
        finally:
            other.close()
        form.get_by_role("button", name="Delete").click()
        question = admin.get_by_role("dialog").filter(has_text='Delete "Emotes"?')
        expect(question).to_contain_text("It has 1 trigger.")
        assert names(folder) == ["Thanks", "Redeems", "Emotes"]
