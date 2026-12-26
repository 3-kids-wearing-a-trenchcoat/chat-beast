"""A beast's folder: `beast.json` and an `images` folder."""

import json
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from pydantic import ValidationError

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
    data = _read(file)
    old_version = data["version"]
    data = upgrade(data)
    settings = _validate(data, file)
    _check_images(settings, folder)
    if old_version < CURRENT_VERSION:
        shutil.copy2(file, file.with_name(f"beast.v{old_version}.backup.json"))
        _write(data, file)
    return settings


def save_beast(settings: BeastSettings, folder: Path) -> None:
    """Save the beast, replacing its file only once the new one is completely written."""
    data = settings.model_dump(mode="json", exclude_none=True)
    _write({"version": CURRENT_VERSION, **data}, folder / BEAST_FILE)


def copy_sample(folder: Path) -> None:
    """Create a folder with the sample beast."""
    shutil.copytree(SAMPLE, folder)


def _read(file: Path) -> dict[str, Any]:
    try:
        # Some Windows editors add a byte order mark, which utf-8-sig accepts.
        data = json.loads(file.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ConfigError(f"There's no beast here: {file} doesn't exist.") from None
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigError(f"{file} can't be read: {error}") from error
    except json.JSONDecodeError as error:
        raise ConfigError(
            f"{file} isn't valid JSON: {error.msg} (line {error.lineno}, column {error.colno})."
        ) from error
    version = data.get("version") if isinstance(data, dict) else None
    if type(version) is not int or version < 1:
        raise ConfigError(f'{file} has no valid "version" number.')
    if version > CURRENT_VERSION:
        raise ConfigError(
            f"{file} was made by a newer Chat Beast (format version {version}; this one knows up "
            f"to {CURRENT_VERSION}). Update Chat Beast to use it."
        )
    return dict(data)


def _validate(data: dict[str, Any], file: Path) -> BeastSettings:
    content = {key: value for key, value in data.items() if key != "version"}
    try:
        return BeastSettings.model_validate(content)
    except ValidationError as error:
        problems = []
        for problem in error.errors():
            place = ".".join(str(part) for part in problem["loc"])
            message = problem["msg"].removeprefix("Value error, ")
            problems.append(f"  - {place}: {message}" if place else f"  - {message}")
        raise ConfigError(f"{file} has mistakes:\n" + "\n".join(problems)) from error


def _check_images(settings: BeastSettings, folder: Path) -> None:
    used = {rule.show for layer in settings.layers for rule in layer.images}
    missing = sorted(name for name in used if not (folder / IMAGES_FOLDER / name).is_file())
    if missing:
        raise ConfigError(f"Images missing from {folder / IMAGES_FOLDER}: {', '.join(missing)}")


def _write(data: dict[str, Any], file: Path) -> None:
    handle, name = tempfile.mkstemp(dir=file.parent, prefix=f".{file.name}.")
    temporary = Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as output:
            json.dump(data, output, indent=2, ensure_ascii=False)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        _replace(file, temporary)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def _replace(file: Path, new: Path) -> None:
    """Windows refuses this while another program has the file open, which a search index, a
    backup or an antivirus program does for a moment."""
    for _ in range(RETRIES):
        try:
            new.replace(file)
        except PermissionError:
            time.sleep(RETRY_SECONDS)
        else:
            return
    new.replace(file)
