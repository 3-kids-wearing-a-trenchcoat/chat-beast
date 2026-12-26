import subprocess
from pathlib import Path

import pytest

from check_release import VERSION_FILE, main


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

    def tag(self, name: str) -> None:
        self._git("tag", name)

    def _git(self, *arguments: str) -> None:
        subprocess.run(["git", *arguments], cwd=self._folder, check=True)


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repository:
    monkeypatch.chdir(tmp_path)
    repository = Repository(tmp_path)
    repository.version("1.9.0")
    return repository


def test_the_first_version_is_released(
    repository: Repository, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main() == 0
    assert capsys.readouterr().out == "release=true\nversion=1.9.0\n"


def test_only_docs_and_tests_make_no_version(
    repository: Repository, capsys: pytest.CaptureFixture[str]
) -> None:
    repository.tag("v1.9.0")
    repository.commit({"docs/index.md": "New", "tests/test_x.py": "", "tools/dummy.py": ""})
    assert main() == 0
    assert "release=false" in capsys.readouterr().out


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
