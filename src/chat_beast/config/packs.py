"""Beast packs: exporting and importing a beast as one file, and its backups (ADRs 0050 to 0052 and
0059)."""

import asyncio
import json
import re
import shutil
import tempfile
import zipfile
import zlib
from collections.abc import Collection, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from datetime import datetime
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import IO
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from chat_beast import __version__
from chat_beast.config.files import (
    BEAST_FILE,
    IMAGES_FOLDER,
    SAMPLE,
    ConfigError,
    beast_data,
    parse,
    replace,
    to_json,
    validate,
)
from chat_beast.config.migrations import CURRENT_VERSION, upgrade
from chat_beast.config.store import BeastStore, image_type, unused_name
from chat_beast.core.beast import BeastSettings
from chat_beast.core.editing import EditError, replace_beast
from chat_beast.core.layers import ImageRule, Layer
from chat_beast.core.traits import TraitSettings

EXTENSION = ".beastpack"
MADE_WITH_FILE = "made-with.json"
"""Says which version of Chat Beast made the pack. It isn't in `beast.json`, because older versions
refuse a beast with fields they don't know, but ignore other files."""
MAX_MADE_WITH_BYTES = 1000
MAX_MEGABYTES = 500
"""The most that an imported pack's files may take up. Backups can have any size."""
MAX_BEAST_FILE_MEGABYTES = 5
MOOD = "mood"
NEW_BEAST = BeastSettings(
    traits={MOOD: TraitSettings(values=("neutral",), default="neutral")},
    layers=(Layer(name="beast", images=(ImageRule(show="neutral.svg"),)),),
)
"""Everything is empty, except that a beast needs a mood. Its image is the sample's."""
DELETE_ATTEMPTS = 30
DELETE_AGAIN_SECONDS = 1.0


@dataclass(frozen=True)
class Backup:
    file_name: str
    time: datetime


@dataclass(eq=False)
class OpenedPack:
    """A pack that was checked, with its images already in the beast's folder."""

    settings: BeastSettings
    """With the names that the images have there."""
    description: str
    """What using it does, e.g. 'Imported "cat.beastpack"'."""
    images: set[str]
    new_images: set[str] = field(repr=False)
    """Those that weren't there before."""


class Packs:
    """Exports the beast, and replaces it with another one. Failures raise an `EditError`.

    Files are read and written in threads, since images can be large and the beast has to go on.
    """

    def __init__(self, store: BeastStore, beast: Path, backups: Path) -> None:
        self._store = store
        self._images = beast / IMAGES_FOLDER
        self._backups = backups
        self._opened: list[OpenedPack] = []

    @property
    def opened_images(self) -> Collection[str]:
        """The images of packs that are open, for showing them before they're used."""
        return {name for pack in self._opened for name in pack.images}

    def backups(self) -> list[Backup]:
        """The newest first."""
        found = []
        with suppress(OSError):
            for file in self._backups.glob(f"*{EXTENSION}"):
                time = datetime.fromtimestamp(file.stat().st_mtime)
                found.append(Backup(file.name, time))
        return sorted(found, key=lambda backup: (backup.time, backup.file_name), reverse=True)

    async def export(self, file: Path) -> None:
        """Write the beast as a pack to share, without the ids of the bot's commands."""
        settings = _without_command_ids(self._store.settings)
        try:
            await asyncio.to_thread(_write_pack, settings, self._images, file)
        except OSError as error:
            raise EditError(f"It couldn't be exported: {error}") from error

    async def open_import(self, file: Path, name: str) -> OpenedPack:
        """Check a pack that can come from anyone, and get it ready to use."""
        return await self._open(file, f'Imported "{name}"', own=False)

    async def open_backup(self, backup: Backup) -> OpenedPack:
        description = f"Restored the backup from {describe_time(backup.time)}"
        return await self._open(self._backups / backup.file_name, description, own=True)

    async def open_new(self) -> OpenedPack:
        """An empty beast, to start one from nothing."""
        pack = BytesIO()
        _write_pack(NEW_BEAST, SAMPLE / IMAGES_FOLDER, pack)
        return await self._open(pack, "Started a new beast", own=True)

    async def use(self, pack: OpenedPack) -> None:
        """Replace the beast with the one in the pack, after backing it up."""
        if pack not in self._opened:
            raise EditError("This pack isn't open anymore. Open it again.")
        before = self._store.settings
        try:
            await asyncio.to_thread(self._back_up, before)
        except OSError as error:
            raise EditError(
                f"Your current beast couldn't be backed up, so it wasn't replaced: {error}"
            ) from error
        if not all((self._images / name).is_file() for name in pack.images):
            raise EditError("The pack's images are gone. Open it again.")
        self._store.save(replace_beast(before, pack.settings, pack.description))
        self._opened.remove(pack)

    async def close(self, pack: OpenedPack) -> None:
        """Forget a pack that wasn't used. If it was, this does nothing."""
        if pack in self._opened:
            self._opened.remove(pack)
            await self._delete(pack.new_images)

    async def _open(self, file: Path | IO[bytes], description: str, own: bool) -> OpenedPack:
        new_images: set[str] = set()
        try:
            settings = await asyncio.to_thread(_unpack, file, self._images, new_images, own)
        except BaseException as error:
            await self._delete(new_images)
            if isinstance(error, ConfigError):
                raise EditError(str(error)) from error
            if isinstance(error, OSError):
                raise EditError(f"The pack couldn't be opened: {error}") from error
            raise
        pack = OpenedPack(settings, description, _images_of(settings), new_images)
        self._opened.append(pack)
        return pack

    async def _delete(self, images: set[str]) -> None:
        """Delete images that were unpacked, unless something else uses them by now.

        Windows refuses it while the browser is still loading one, so it's tried again for a while.
        """
        for attempt in range(DELETE_ATTEMPTS):
            if attempt:
                await asyncio.sleep(DELETE_AGAIN_SECONDS)
            unused = images - set(self.opened_images) - _images_of(self._store.settings)
            for name in unused:
                with suppress(OSError):
                    (self._images / name).unlink(missing_ok=True)
            if not any((self._images / name).exists() for name in unused):
                return

    def _back_up(self, settings: BeastSettings) -> None:
        self._backups.mkdir(exist_ok=True)
        name = f"{datetime.now():%Y-%m-%d %H.%M.%S}"
        file = self._backups / f"{name}{EXTENSION}"
        number = 2
        while file.exists():
            file = self._backups / f"{name} ({number}){EXTENSION}"
            number += 1
        handle, temporary = tempfile.mkstemp(dir=self._backups, prefix=".", suffix=".tmp")
        try:
            with open(handle, "wb") as output:
                _write_pack(settings, self._images, output)
            replace(file, Path(temporary))
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise


def describe_time(time: datetime) -> str:
    return f"{time:%B} {time.day}, {time.year}, {time:%H:%M}"


def _images_of(settings: BeastSettings) -> set[str]:
    return {rule.show for layer in settings.layers for rule in layer.images}


def _without_command_ids(settings: BeastSettings) -> BeastSettings:
    """So that a pack from someone else can't run anything in the streamer's bot (ADR 0038)."""
    data = settings.model_dump()
    for rule in data["rules"]:
        rule["do"]["command"]["id"] = None
    return BeastSettings.model_validate(data)


def _write_pack(settings: BeastSettings, images: Path, target: Path | IO[bytes]) -> None:
    # Files can have dates that ZIP files don't support.
    with ZipFile(target, "w", strict_timestamps=False) as archive:
        archive.writestr(BEAST_FILE, to_json(beast_data(settings)), ZIP_DEFLATED)
        archive.writestr(MADE_WITH_FILE, to_json({"chat_beast": __version__}))
        for name in sorted(_images_of(settings)):
            # The other formats are compressed already.
            method = ZIP_DEFLATED if name.lower().endswith(".svg") else ZIP_STORED
            archive.write(images / name, f"{IMAGES_FOLDER}/{name}", method)


def _unpack(file: Path | IO[bytes], images: Path, new_images: set[str], own: bool) -> BeastSettings:
    """Check a pack and put its images into the folder. Adds the names of new ones to
    `new_images`. Only the streamer's own backups keep the ids of the bot's commands."""
    try:
        with ZipFile(file) as archive:
            files = {info.filename: info for info in archive.infolist()}
            settings = _read_settings(archive, files, own)
            if not own:
                settings = _without_command_ids(settings)
            used = sorted(_images_of(settings))
            missing = [name for name in used if f"{IMAGES_FOLDER}/{name}" not in files]
            if missing:
                raise ConfigError(f"These images are missing from the pack: {', '.join(missing)}")
            infos = {name: files[f"{IMAGES_FOLDER}/{name}"] for name in used}
            if not own and sum(info.file_size for info in infos.values()) > MAX_MEGABYTES * 2**20:
                raise ConfigError(f"The pack's images take up more than {MAX_MEGABYTES} MB.")
            with _blaming_the_version(archive, files, own):
                names = {
                    name: _unpack_image(archive, info, name, images, new_images, own)
                    for name, info in infos.items()
                }
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError) as error:
        raise ConfigError("This isn't a beast pack, or the file is damaged.") from error
    data = settings.model_dump()
    for layer in data["layers"]:
        for rule in layer["images"]:
            rule["show"] = names[rule["show"]]
    return BeastSettings.model_validate(data)


def _read_settings(archive: ZipFile, files: dict[str, zipfile.ZipInfo], own: bool) -> BeastSettings:
    info = files.get(BEAST_FILE)
    if info is None or info.file_size > MAX_BEAST_FILE_MEGABYTES * 2**20:
        raise ConfigError("This isn't a beast pack.")
    with _blaming_the_version(archive, files, own):
        data = upgrade(parse(archive.read(info), "The beast in this pack", CURRENT_VERSION))
        settings = validate(BeastSettings, data, "The beast in this pack")
        if MOOD not in settings.traits:
            raise ConfigError("The beast in this pack has no moods.")
    return settings


@contextmanager
def _blaming_the_version(
    archive: ZipFile, files: dict[str, zipfile.ZipInfo], own: bool
) -> Iterator[None]:
    """If something in the pack can't be used and a newer Chat Beast made it, say that instead."""
    try:
        yield
    except ConfigError as error:
        made_with = _made_with(archive, files)
        if made_with is None or made_with <= _numbers(__version__):
            raise
        version = ".".join(str(number) for number in made_with)
        raise ConfigError(
            f"This {'backup' if own else 'beast pack'} was made with Chat Beast {version}, and you "
            f"have {__version__}. Update Chat Beast to use it."
        ) from error


def _made_with(archive: ZipFile, files: dict[str, zipfile.ZipInfo]) -> tuple[int, ...] | None:
    """The version that made the pack, or None if it doesn't say, as in packs from 1.0.0."""
    info = files.get(MADE_WITH_FILE)
    if info is None or info.file_size > MAX_MADE_WITH_BYTES:
        return None
    try:
        return _numbers(json.loads(archive.read(info))["chat_beast"])
    except (ValueError, KeyError, TypeError):
        return None


def _numbers(version: str) -> tuple[int, ...]:
    """The numbers in a version such as "1.10.0", for comparing it."""
    if not re.fullmatch(r"[0-9]{1,4}(\.[0-9]{1,4}){2}", version):
        raise ValueError(f"{version!r} isn't a version")
    return tuple(int(number) for number in version.split("."))


def _unpack_image(
    archive: ZipFile,
    info: zipfile.ZipInfo,
    name: str,
    folder: Path,
    new_images: set[str],
    own: bool,
) -> str:
    """Put an image into the folder, unless it's already there. Returns its name there."""
    if _is_there(folder, name, info):
        return name
    with archive.open(info) as source:
        start = source.read(4096)
        original = PurePosixPath(name)
        # The streamer can have put images into the folder that can't be chosen in the GUI.
        extension = image_type(start) or (original.suffix if own else None)
        if extension is None:
            raise ConfigError(
                f'"{name}" isn\'t an image that works here. Packs can have PNG, GIF, WebP, JPEG '
                "and SVG images."
            )
        stem = re.sub(r"(-\d+)+$", "", original.stem)  # The number is added again.
        new_name = unused_name(folder, stem, extension)
        with (folder / new_name).open("xb") as target:
            new_images.add(new_name)
            target.write(start)
            shutil.copyfileobj(source, target)
    return new_name


def _is_there(folder: Path, name: str, info: zipfile.ZipInfo) -> bool:
    """Whether the folder has the same image under the same name, as after an earlier import."""
    # The name can be anything, so it's only compared with those of real files.
    file = next((file for file in folder.iterdir() if file.name == name), None)
    if file is None or not file.is_file() or file.stat().st_size != info.file_size:
        return False
    checksum = 0
    with file.open("rb") as content:
        while part := content.read(2**20):
            checksum = zlib.crc32(part, checksum)
    return checksum == info.CRC
