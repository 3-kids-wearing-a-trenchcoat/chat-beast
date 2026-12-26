import json
import socket
from pathlib import Path

import pytest

from chat_beast.app import beast_in, main
from chat_beast.config import copy_sample, load_beast


def test_a_mistake_in_the_config_stops_it_with_a_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "beast.json").write_text(json.dumps({"version": 1}), encoding="utf-8")
    assert main(["--beast", str(tmp_path)]) == 1
    assert "has mistakes" in capsys.readouterr().err


def test_a_taken_port_stops_it_with_a_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    copy_sample(tmp_path / "beast")
    with socket.create_server(("127.0.0.1", 0)) as taken:
        port = taken.getsockname()[1]
        assert main(["--beast", str(tmp_path / "beast"), "--port", str(port)]) == 1
    assert f"Port {port} can't be used: another program" in capsys.readouterr().err


def test_the_first_start_uses_a_copy_of_the_sample(tmp_path: Path) -> None:
    beast = beast_in(tmp_path / "data")
    load_beast(beast)
    (beast / "images" / "mine.svg").touch()
    assert beast_in(tmp_path / "data") == beast
    assert (beast / "images" / "mine.svg").exists()
