"""Says whether merging this into `main` releases a version, and checks its number and release notes
(ADRs 0047 and 0061).

    python tools/check_release.py

Compares the program with the newest version tag. Fails if it changed but its number wasn't raised,
or if the changelog has no section for the new version.
"""

import re
import subprocess
import sys
from pathlib import Path

VERSION_FILE = Path("src/chat_beast/__init__.py")
CHANGELOG = Path("CHANGELOG.md")
PROGRAM = (
    "src",
    "packaging",
    "tools/build_windows.py",
    "environment.yml",
    "pyproject.toml",
    "LICENSE",
)
"""What the released program is made from. Anything else, such as docs and tests, isn't in it."""

type Version = tuple[int, int, int]


def main() -> int:
    current = _version_in(VERSION_FILE.read_text(encoding="utf-8"))
    released = [version for tag in _git("tag").split() if (version := _version_of(tag))]
    newest = max(released, default=None)
    changed = newest is None or bool(_git("diff", "--name-only", _tag(newest), "--", *PROGRAM))
    if changed and newest is not None and current <= newest:
        print(
            f"The program changed since {_tag(newest)}, so it needs a higher version number in "
            f"{VERSION_FILE}. It's {_text(current)} now.",
            file=sys.stderr,
        )
        return 1
    notes = _notes_for(current)
    if changed and not notes:
        print(
            f'{CHANGELOG} needs a section "## {_text(current)}" that says what\'s new. '
            "It becomes the release notes.",
            file=sys.stderr,
        )
        return 1
    # In the format of GitHub's $GITHUB_OUTPUT.
    print(f"release={str(changed).lower()}")
    print(f"version={_text(current)}")
    if changed:
        print(f"notes<<END_OF_NOTES\n{notes}\nEND_OF_NOTES")
    return 0


def _notes_for(version: Version) -> str:
    """The version's section of the changelog, or nothing if it has none."""
    if not CHANGELOG.exists():
        return ""
    # Each section starts with its version, and goes on until the next one.
    for section in re.split(r"^## ", CHANGELOG.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]:
        title, _, notes = section.partition("\n")
        if title.strip() == _text(version):
            # On the Releases page, the version is the title, so the headings move up one level.
            return re.sub(r"^###", "##", notes, flags=re.MULTILINE).strip()
    return ""


def _version_in(code: str) -> Version:
    found = re.search(r'^__version__ = "(.+)"$', code, re.MULTILINE)
    version = _version_of(f"v{found[1]}") if found else None
    if version is None:
        raise SystemExit(f"{VERSION_FILE} has no version number like 1.2.3.")
    return version


def _version_of(tag: str) -> Version | None:
    found = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", tag)
    return (int(found[1]), int(found[2]), int(found[3])) if found else None


def _text(version: Version) -> str:
    return ".".join(str(number) for number in version)


def _tag(version: Version) -> str:
    return f"v{_text(version)}"


def _git(*arguments: str) -> str:
    return subprocess.run(["git", *arguments], capture_output=True, text=True, check=True).stdout


if __name__ == "__main__":
    sys.exit(main())
