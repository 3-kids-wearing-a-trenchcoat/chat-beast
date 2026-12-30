import subprocess
from pathlib import Path

import pytest

from check_release import CHANGELOG, VERSION_FILE, main


class Repository:
    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._git("init", "-q")

    def commit(self, files: dict[str, str]) -> None:
        for name, content in files.items():
            file = self._folder / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(content, encoding="utf-8")
        self._git("add", "-A")
        self._git("-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-qm", "x")

    def version(self, number: str) -> None:
        self.commit({str(VERSION_FILE): f'"""About."""\n\n__version__ = "{number}"\n'})

    def changelog(self, text: str) -> None:
        self.commit({str(CHANGELOG): text})

    def tag(self, name: str) -> None:
        self._git("tag", name)

    def _git(self, *arguments: str) -> None:
        subprocess.run(["git", *arguments], cwd=self._folder, check=True)


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repository:
    monkeypatch.chdir(tmp_path)
    repository = Repository(tmp_path)
    repository.version("1.9.0")
    repository.changelog("# Changelog\n\n## 1.10.0\n\nNewer.\n\n## 1.9.0\n\nOlder.\n")
    return repository


def test_the_first_version_is_released(
    repository: Repository, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main() == 0
    assert capsys.readouterr().out == (
        "release=true\nversion=1.9.0\nnotes<<END_OF_NOTES\nOlder.\nEND_OF_NOTES\n"
    )


def test_only_docs_and_tests_make_no_version(
    repository: Repository, capsys: pytest.CaptureFixture[str]
) -> None:
    repository.tag("v1.9.0")
    repository.commit({"docs/index.md": "New", "tests/test_x.py": "", "tools/dummy.py": ""})
    assert main() == 0
    out = capsys.readouterr().out
    assert "release=false" in out
    assert "notes" not in out


def test_a_changed_program_needs_a_higher_number(
    repository: Repository, capsys: pytest.CaptureFixture[str]
) -> None:
    repository.tag("v1.9.0")
    repository.commit({"src/chat_beast/app.py": "new = True"})
    assert main() == 1
    assert "needs a higher version number" in capsys.readouterr().err

    repository.version("1.10.0")  # Higher than 1.9, although it comes first in the alphabet.
    assert main() == 0
    assert "release=true\nversion=1.10.0" in capsys.readouterr().out


def test_a_lower_number_is_refused(repository: Repository) -> None:
    repository.tag("v1.10.0")
    repository.tag("something-else")
    repository.version("1.9.1")
    assert main() == 1


def test_the_notes_are_the_section_of_the_version(
    repository: Repository, capsys: pytest.CaptureFixture[str]
) -> None:
    repository.version("1.10.0")
    repository.changelog(
        "# Changelog\n\n## 1.10.0\n\n### What's new\n\n* **Hats** ## 1\n\n## 1.9.0\n\nOlder.\n"
    )
    assert main() == 0
    out = capsys.readouterr().out
    assert "notes<<END_OF_NOTES\n## What's new\n\n* **Hats** ## 1\nEND_OF_NOTES\n" in out


@pytest.mark.parametrize(
    "changelog", ["# Changelog\n\n## 1.9.0\n\nOlder.\n", "## 1.10.0\n\n## 1.9.0\n"]
)
def test_a_new_version_needs_notes(
    repository: Repository, capsys: pytest.CaptureFixture[str], changelog: str
) -> None:
    repository.version("1.10.0")
    repository.changelog(changelog)
    assert main() == 1
    assert 'needs a section "## 1.10.0"' in capsys.readouterr().err
