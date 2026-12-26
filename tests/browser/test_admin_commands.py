"""The Commands tab of the admin GUI, used in Chromium with a stand-in for Mix It Up."""

import json
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Locator, Page, expect

from conftest import Program
from dummy_mix_it_up import DummyMixItUp

pytestmark = pytest.mark.browser

BECOMES_ANGRY = 'When the mood becomes angry, run "Red lights"'
CHANGE = {"beasttrait": "mood", "beastold": "neutral", "beastnew": "angry"}


def saved_rules(folder: Path) -> Any:
    return json.loads((folder / "beast.json").read_text(encoding="utf-8"))["rules"]


@pytest.fixture
def admin(chromium_page: Page, program: Program) -> Page:
    chromium_page.set_viewport_size({"width": 1200, "height": 900})
    chromium_page.goto(f"{program.address}/admin")
    chromium_page.get_by_role("tab", name="Commands").click()
    return chromium_page


@pytest.fixture
def form(admin: Page) -> Locator:
    return admin.get_by_role("dialog").first


def choose(admin: Page, form: Locator, field: str, option: str) -> None:
    form.get_by_role("combobox", name=field).click()
    admin.get_by_role("option", name=option, exact=True).click()
    # The list fades out, and the next one may have the same options.
    expect(admin.get_by_role("option")).to_have_count(0)


def add_rule(admin: Page, form: Locator, mood: str = "angry", command: str = "Red lights") -> None:
    admin.get_by_role("button", name="Add command").click()
    choose(admin, form, "To", mood)
    choose(admin, form, "Run this command", command)
    form.get_by_role("button", name="Save").click()
    expect(form).to_be_hidden()


def make_angry(admin: Page) -> None:
    admin.get_by_role("tab", name="Live").click()
    admin.get_by_role("button", name="Redeem: Make it angry").click()
    expect(admin.get_by_text("Mood: angry")).to_be_visible()


def wait_for_runs(admin: Page, mix_it_up: DummyMixItUp, count: int) -> None:
    for _ in range(100):
        if len(mix_it_up.runs) >= count:
            break
        admin.wait_for_timeout(50)
    assert len(mix_it_up.runs) == count


def test_a_command_runs_with_its_values_when_the_mood_changes(
    admin: Page, form: Locator, folder: Path, mix_it_up: DummyMixItUp
) -> None:
    admin.get_by_role("button", name="Add command").click()
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text("Choose a command.")
    choose(admin, form, "To", "angry")
    choose(admin, form, "Run this command", "Red lights")
    form.get_by_role("button", name="Add value").click()
    form.get_by_label("Name").fill("message")
    form.get_by_label("Value", exact=True).fill("RUN! 🤖")
    form.get_by_label("At most once every").fill("30")
    form.get_by_role("button", name="Save").click()
    expect(admin.get_by_text(f"{BECOMES_ANGRY}, at most once every 30 s")).to_be_visible()
    assert saved_rules(folder) == [
        {
            "when": {"type": "trait_changed", "trait": "mood", "new": "angry"},
            "do": {
                "type": "run_command",
                "command": {"id": mix_it_up.commands[0]["ID"], "name": "Red lights"},
                "values": {"message": "RUN! 🤖"},
            },
            "cooldown_seconds": 30,
        }
    ]

    make_angry(admin)
    wait_for_runs(admin, mix_it_up, 1)
    assert mix_it_up.runs == [("Red lights", {**CHANGE, "beastmessage": "RUN! 🤖"})]


def test_testing_a_rule_runs_it_and_leaves_the_beast_alone(
    admin: Page, form: Locator, mix_it_up: DummyMixItUp
) -> None:
    add_rule(admin, form)
    admin.get_by_role("button", name=f"Test: {BECOMES_ANGRY}").click()
    expect(admin.get_by_text("Mix It Up accepted it.")).to_be_visible()
    assert mix_it_up.runs == [("Red lights", CHANGE)]
    expect(admin.get_by_text("Mood: neutral")).to_be_visible()


def test_a_problem_shows_until_a_command_runs_again(
    admin: Page, form: Locator, mix_it_up: DummyMixItUp
) -> None:
    add_rule(admin, form)
    red_lights = mix_it_up.commands.pop(0)
    make_angry(admin)
    problem = '"Red lights" no longer exists in Mix It Up.'
    warning = admin.locator("aside").get_by_text(f"A command didn't run: {problem}")
    expect(warning).to_be_visible()
    admin.get_by_role("tab", name="Commands").click()
    on_the_rule = admin.get_by_text(f"The last time, it didn't run: {problem}")
    expect(on_the_rule).to_be_visible()

    mix_it_up.commands.append(red_lights)
    admin.get_by_role("button", name=f"Test: {BECOMES_ANGRY}").click()
    expect(on_the_rule).to_be_hidden()
    expect(warning).to_be_hidden()


def test_a_rule_can_be_changed_and_deleted(admin: Page, form: Locator, folder: Path) -> None:
    add_rule(admin, form)
    admin.get_by_role("button", name=BECOMES_ANGRY, exact=True).click()
    choose(admin, form, "When the mood changes from", "angry")
    form.get_by_role("button", name="Save").click()
    expect(form).to_contain_text('a change from "angry" to itself never happens')
    choose(admin, form, "To", "Any mood")
    choose(admin, form, "Run this command", "Lights off")
    form.get_by_role("button", name="Save").click()
    changed = 'When the mood stops being angry, run "Lights off"'
    admin.get_by_role("button", name=changed, exact=True).click()
    form.get_by_role("button", name="Delete").click()
    expect(form).to_be_hidden()
    assert saved_rules(folder) == []


def test_without_mix_it_up_the_form_says_so_and_tries_again(
    admin: Page, form: Locator, mix_it_up: DummyMixItUp
) -> None:
    commands, mix_it_up.commands = mix_it_up.commands, []
    admin.get_by_role("button", name="Add command").click()
    expect(form).to_contain_text("Mix It Up has no commands of your own yet.")
    mix_it_up.commands = commands
    form.get_by_role("button", name="Try again").click()
    expect(form.get_by_role("button", name="Try again")).to_be_hidden()
    choose(admin, form, "Run this command", "Red lights")


def test_deleting_a_mood_asks_about_its_commands(admin: Page, form: Locator, folder: Path) -> None:
    add_rule(admin, form, mood="sad")
    admin.get_by_role("tab", name="Moods").click()
    admin.locator(".card", has_text="sad").click()
    form.get_by_role("button", name="Delete").click()
    question = admin.get_by_role("dialog").last
    expect(question).to_contain_text('Command: When the mood becomes sad, run "Red lights"')
    question.get_by_role("button", name="Delete mood").click()
    expect(question).to_be_hidden()
    assert [rule["when"]["new"] for rule in saved_rules(folder)] == ["neutral"]


def test_the_setup_tab_checks_the_connection(admin: Page, mix_it_up: DummyMixItUp) -> None:
    admin.get_by_role("tab", name="Setup").click()
    expect(admin.get_by_text("Connected: the beast can run commands")).to_be_visible()
    mix_it_up.shutdown()
    mix_it_up.server_close()
    admin.get_by_role("button", name="Check").click()
    expect(admin.get_by_text("Not connected: Mix It Up isn't running")).to_be_visible()
