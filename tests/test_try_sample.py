import runpy
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest

from chat_beast import app
from chat_beast.config import load_beast

SCRIPT = Path(__file__).parents[1] / "tools" / "try_sample.py"


def test_it_runs_a_copy_of_the_sample_and_deletes_it_afterwards(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    used: list[Path] = []

    def run(arguments: Sequence[str]) -> int:
        beast, folder, port, number = arguments
        assert (beast, port, number) == ("--beast", "--port", "1234")
        load_beast(Path(folder))
        (Path(folder) / "images" / "mine.svg").touch()
        used.append(Path(folder))
        return 0

    monkeypatch.setattr(app, "main", run)
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--port", "1234"])
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(SCRIPT), run_name="__main__")

    assert stopped.value.code == 0
    assert len(used) == 1
    assert not used[0].exists()
