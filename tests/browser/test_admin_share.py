"""The Backup & share tab of the admin GUI, used in Chromium."""

from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from chat_beast.config import BeastStore, load_beast
from chat_beast.core.editing import add_rule, make_rule
from conftest import Program, saved_beast

pytestmark = pytest.mark.browser

RULE = {
    "when": {"type": "trait_changed", "trait": "mood", "new": "angry"},
    "do": {"type": "run_command", "command": {"id": "123", "name": "Red lights"}},
}


@pytest.fixture
def folder(folder: Path) -> Path:
    """The sample beast, with a rule."""
    store = BeastStore(load_beast(folder), folder, lambda _: None)
    store.save(add_rule(store.settings, make_rule(RULE)))
    return folder


@pytest.fixture
def share(chromium_page: Page, program: Program) -> Page:
    chromium_page.goto(f"{program.address}/admin?tab=Backup %26 share")
    return chromium_page


def export(share: Page, file: Path) -> Path:
    with share.expect_download() as download:
        share.get_by_role("button", name="Export my beast").click()
    assert download.value.suggested_filename == "My beast.beastpack"
    download.value.save_as(file)
    return file


def choose(share: Page, file: Path) -> None:
    with share.expect_file_chooser() as chooser:
        share.get_by_role("button", name="Choose a beast pack").click()
    chooser.value.set_files(file)


def moods(folder: Path) -> list[str]:
    values: list[str] = saved_beast(folder)["traits"]["mood"]["values"]
    return values


def test_a_beast_is_exported_imported_undone_and_restored(
    share: Page, program: Program, folder: Path, tmp_path: Path
) -> None:
    pack = export(share, tmp_path / "cat.beastpack")
    # Now it's a different beast, so that importing the pack changes something.
    share.get_by_role("tab", name="Moods").click()
    share.get_by_role("button", name="happy").click()
    share.get_by_role("textbox", name="Name").fill("joyful")
    share.get_by_role("button", name="Save").click()
    expect(share.get_by_text('Last change: Renamed "happy" to "joyful"')).to_be_visible()

    share.get_by_role("tab", name="Backup & share").click()
    expect(share.get_by_text("There are none yet.")).to_be_visible()
    choose(share, pack)
    dialog = share.get_by_role("dialog")
    expect(dialog).to_contain_text("It has 7 moods, 4 triggers in 3 groups and 1 command")
    expect(dialog).to_contain_text("Its commands do nothing until you choose")
    expect(dialog.get_by_text("happy")).to_be_visible()
    loaded = "images => images.length == 7 && images.every(image => image.naturalWidth > 0)"
    share.wait_for_function(
        f"({loaded})([...document.querySelectorAll('[role=dialog] img')])", timeout=5000
    )
    dialog.get_by_role("button", name="Keep my current beast").click()
    expect(dialog).to_have_count(0)
    assert "joyful" in moods(folder)

    choose(share, pack)
    dialog.get_by_role("button", name="Replace my beast").click()
    expect(dialog).to_have_count(0)
    expect(share.get_by_text('Last change: Imported "cat.beastpack"')).to_be_visible()
    assert "happy" in moods(folder)
    assert "id" not in saved_beast(folder)["rules"][0]["do"]["command"]

    share.get_by_role("button", name="Undo", exact=True).click()
    expect(share.get_by_text("Nothing to undo")).to_be_visible()
    assert "joyful" in moods(folder)

    choose(share, pack)
    dialog.get_by_role("button", name="Replace my beast").click()
    expect(share.get_by_role("button", name="Restore the backup")).to_have_count(2)
    share.get_by_role("button", name="Restore the backup").first.click()
    expect(dialog).not_to_contain_text("Its commands do nothing")
    dialog.get_by_role("button", name="Replace my beast").click()
    expect(share.get_by_text("Last change: Restored the backup from")).to_be_visible()
    assert "joyful" in moods(folder)
    assert saved_beast(folder)["rules"][0]["do"]["command"]["id"] == "123"


def test_the_images_of_an_open_pack_are_shown_before_it_is_used(
    share: Page, folder: Path, tmp_path: Path
) -> None:
    """They get other names here, as the folder has different images with the same names."""
    pack = export(share, tmp_path / "cat.beastpack")
    before = {file.name for file in (folder / "images").iterdir()}
    for image in (folder / "images").iterdir():
        image.write_text(image.read_text(encoding="utf-8") + "<!-- mine -->", encoding="utf-8")
    choose(share, pack)
    dialog = share.get_by_role("dialog")
    expect(dialog.locator("img")).to_have_count(7)
    sources = [image.get_attribute("src") for image in dialog.locator("img").all()]
    assert "/images/happy-1.svg" in sources
    share.wait_for_function(
        "[...document.querySelectorAll('[role=dialog] img')].every(image => image.naturalWidth > 0)"
    )
    dialog.get_by_role("button", name="Keep my current beast").click()
    expect(dialog).to_have_count(0)
    assert {file.name for file in (folder / "images").iterdir()} == before


def test_a_file_that_isnt_a_pack_is_refused(share: Page, tmp_path: Path) -> None:
    for name, message in {
        "cat.beastpack": "This isn't a beast pack, or the file is damaged.",
        "cat.png": "Choose one beast pack of at most 500 MB.",
    }.items():
        (tmp_path / name).write_text("{}")
        choose(share, tmp_path / name)
        expect(share.get_by_text(message)).to_be_visible()


def test_an_import_forgets_what_chat_asked_for(
    share: Page, program: Program, tmp_path: Path
) -> None:
    pack = export(share, tmp_path / "cat.beastpack")
    program.dummy_bot("event", "kind=redeem", "reward=Make it angry")
    expect(share.get_by_text("Mood: angry")).to_be_visible()
    choose(share, pack)
    share.get_by_role("button", name="Replace my beast").click()
    expect(share.get_by_text("Mood: neutral")).to_be_visible()


def test_starting_a_new_beast_asks_first_and_can_be_undone(share: Page, folder: Path) -> None:
    before = saved_beast(folder)
    dialog = share.get_by_role("dialog").filter(has_text="Replace your beast")
    share.get_by_role("button", name="Start a new beast").click()
    expect(dialog).to_contain_text("It has 1 mood, no triggers and no commands")
    dialog.get_by_role("button", name="Keep my current beast").click()
    expect(dialog).to_be_hidden()
    assert saved_beast(folder) == before
    share.get_by_role("button", name="Start a new beast").click()
    dialog.get_by_role("button", name="Replace my beast").click()
    expect(dialog).to_be_hidden()
    assert moods(folder) == ["neutral"]
    share.get_by_role("tab", name="Triggers").click()
    expect(share.get_by_text("There are no groups yet")).to_be_visible()
    expect(share.get_by_role("button", name="Add trigger")).to_be_disabled()
    share.get_by_role("button", name="Undo").click()
    expect(share.get_by_role("group", name="Redeems")).to_be_visible()
    assert saved_beast(folder) == before
