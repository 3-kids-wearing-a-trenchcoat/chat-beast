"""Packs that released versions made still have to work (ADR 0060).

Each file in `old_packs` is a backup that the version in its name really made, of a beast that uses
every setting that version had. Never change one: if a test fails, an upgrade is missing.
"""

import asyncio
import shutil
from pathlib import Path

import pytest

from chat_beast.config import BeastStore, Packs, copy_sample, load_beast
from chat_beast.core.beast import BeastSettings

OLD_PACKS = sorted((Path(__file__).parent / "old_packs").glob("*.beastpack"))


def restore(pack: Path, folder: Path) -> BeastSettings:
    """Restore a pack as a backup, and load the beast like the next start of the program does."""
    beast, backups = folder / "beast", folder / "Backups"
    copy_sample(beast)
    backups.mkdir()
    shutil.copy(pack, backups)
    packs = Packs(BeastStore(load_beast(beast), beast, lambda edit: None), beast, backups)

    async def replace() -> None:
        [backup] = packs.backups()
        await packs.use(await packs.open_backup(backup))

    asyncio.run(replace())
    return load_beast(beast)


@pytest.mark.parametrize("pack", OLD_PACKS, ids=lambda pack: pack.stem)
def test_packs_from_every_version_still_work(pack: Path, tmp_path: Path) -> None:
    settings = restore(pack, tmp_path)
    assert settings.rules[0].do.command.id


def test_a_beast_from_1_0_0_is_still_the_same(tmp_path: Path) -> None:
    settings = restore(OLD_PACKS[0].with_name("1.0.0.beastpack"), tmp_path)
    mood = settings.traits["mood"]
    assert (mood.values, mood.default) == (("calm", "glad", "cross", "dozy"), "calm")
    assert [
        (group.name, group.mode.type, [trigger.type for trigger in group.triggers])
        for group in mood.groups
    ] == [
        ("Big moments", "interrupt", ["raid", "cheer", "custom"]),
        ("Thanks", "turns", ["donation", "sub", "follow"]),
        ("Redeems", "replace", ["redeem"]),
        ("Chat", "vote", ["emotes", "redeem"]),
    ]
    emotes = mood.groups[3].triggers[0]
    assert emotes.type == "emotes"
    assert emotes.emotes == {"PogChamp": "glad", "BabyRage": "cross"}
    assert not emotes.ignore_case_and_punctuation
    assert [rule.when for rule in settings.layers[0].images] == [
        {},
        {"mood": "glad"},
        {"mood": "cross"},
        {"mood": "dozy"},
    ]
    [rule] = settings.rules
    assert (rule.when.old, rule.when.new, rule.cooldown_seconds) == ("calm", "cross", 60)
    assert (rule.do.command.name, rule.do.values) == ("Red lights", {"color": "red"})
    assert settings.placement.height_percent == 40


def test_a_beast_from_1_1_0_still_ignores_capital_letters_and_punctuation(tmp_path: Path) -> None:
    settings = restore(OLD_PACKS[0].with_name("1.1.0.beastpack"), tmp_path)
    emotes = settings.traits["mood"].groups[3].triggers[0]
    assert emotes.type == "emotes"
    assert emotes.ignore_case_and_punctuation
