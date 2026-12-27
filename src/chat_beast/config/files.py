"""A beast's folder: `beast.json` and an `images` folder."""

import json
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from chat_beast.config.migrations import CURRENT_VERSION, upgrade
from chat_beast.core.beast import BeastSettings

BEAST_FILE = "beast.json"
IMAGES_FOLDER = "images"
SAMPLE = Path(__file__).parent / "sample"
RETRIES = 20
RETRY_SECONDS = 0.05


class ConfigError(Exception):
    """The config can't be used. The message says why, in words meant for the streamer."""


def load_beast(folder: Path) -> BeastSettings:
    """Load and check the beast in a folder, upgrading its file if it's from an older version."""
    file = folder / BEAST_FILE
    try:
        data = parse(read(file), str(file), CURRENT_VERSION)
    except FileNotFoundError:
        raise ConfigError(f"There's no beast here: {file} doesn't exist.") from None
    old_version = data["version"]
    data = upgrade(data)
    settings = validate(BeastSettings, data, str(file))
    _check_images(settings, folder)
    if old_version < CURRENT_VERSION:
        shutil.copy2(file, file.with_name(f"beast.v{old_version}.backup.json"))
        write(data, file)
    return settings


def save_beast(settings: BeastSettings, folder: Path) -> None:
    """Save the beast, replacing its file only once the new one is completely written."""
    write(beast_data(settings), folder / BEAST_FILE)


def beast_data(settings: BeastSettings) -> dict[str, Any]:
    """What `beast.json` contains."""
    return {"version": CURRENT_VERSION, **settings.model_dump(mode="json", exclude_none=True)}


def copy_sample(folder: Path) -> None:
    """Create a folder with the sample beast."""
    shutil.copytree(SAMPLE, folder)


def read(file: Path) -> bytes:
    """A file's content. If it doesn't exist, that's a `FileNotFoundError`."""
    try:
        return file.read_bytes()
    except FileNotFoundError:
        raise
    except OSError as error:
        raise ConfigError(f"{file} can't be read: {error}") from error


def parse(content: bytes, source: str, newest: int) -> dict[str, Any]:
    """The data in a file that has a version number, up to the newest one that's known here.
    Messages call it by its `source`."""
    try:
        # Some Windows editors add a byte order mark, which utf-8-sig accepts.
        data = json.loads(content.decode("utf-8-sig"))
    except (UnicodeDecodeError, RecursionError) as error:
        raise ConfigError(f"{source} can't be read: {error}") from error
    except json.JSONDecodeError as error:
        raise ConfigError(
            f"{source} isn't valid JSON: {error.msg} (line {error.lineno}, column {error.colno})."
        ) from error
    version = data.get("version") if isinstance(data, dict) else None
    if type(version) is not int or version < 1:
        raise ConfigError(f'{source} has no valid "version" number.')
    if version > newest:
        raise ConfigError(
            f"{source} was made by a newer Chat Beast (format version {version}; this one knows up "
            f"to {newest}). Update Chat Beast to use it."
        )
    return dict(data)


def validate[Model: BaseModel](model: type[Model], data: dict[str, Any], source: str) -> Model:
    """Turn data with a version number into settings."""
    content = {key: value for key, value in data.items() if key != "version"}
    try:
        return model.model_validate(content)
    except ValidationError as error:
        problems = []
        for problem in error.errors():
            place = ".".join(str(part) for part in problem["loc"])
            message = problem["msg"].removeprefix("Value error, ")
            problems.append(f"  - {place}: {message}" if place else f"  - {message}")
        raise ConfigError(f"{source} has mistakes:\n" + "\n".join(problems)) from error


def _check_images(settings: BeastSettings, folder: Path) -> None:
    used = {rule.show for layer in settings.layers for rule in layer.images}
    missing = sorted(name for name in used if not (folder / IMAGES_FOLDER / name).is_file())
    if missing:
        raise ConfigError(f"Images missing from {folder / IMAGES_FOLDER}: {', '.join(missing)}")


def to_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def write(data: dict[str, Any], file: Path) -> None:
    """Write a file, replacing the old one only once the new one is complete."""
    handle, name = tempfile.mkstemp(dir=file.parent, prefix=f".{file.name}.")
    temporary = Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as output:
            output.write(to_json(data))
            output.flush()
            os.fsync(output.fileno())
        replace(file, temporary)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def replace(file: Path, new: Path) -> None:
    """Move a new file into another one's place. Windows refuses this while another program
    has the old one open, which a search index, a backup or an antivirus program does for a
    moment."""
    for _ in range(RETRIES):
        try:
            new.replace(file)
        except PermissionError:
            time.sleep(RETRY_SECONDS)
        else:
            return
    new.replace(file)
