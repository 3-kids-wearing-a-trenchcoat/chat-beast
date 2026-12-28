import socket
from collections.abc import Iterator

import pytest

from chat_beast.server import PortTaken, listen, next_free, why_not


@pytest.fixture
def taken() -> Iterator[int]:
    with socket.create_server(("127.0.0.1", 0)) as listening:
        yield listening.getsockname()[1]


def test_a_taken_port_is_reported(taken: int) -> None:
    with pytest.raises(PortTaken, match=f"Another program is using port {taken}") as error:
        listen(taken)
    assert error.value.port == taken
    assert "Another program" in (why_not(taken) or "")


def test_the_next_free_port_can_be_used(taken: int) -> None:
    free = next_free(taken - 1)
    assert free != taken
    for listening in listen(free):
        listening.close()


@pytest.mark.parametrize(
    ("port", "reason"),
    [
        (0, "from 1024 to 65535"),
        (80, "from 1024"),
        (65536, "to 65535"),
        (8911, "Mix It Up uses"),
        (6666, "Browsers and OBS don't open"),
    ],
)
def test_some_ports_never_work(port: int, reason: str) -> None:
    assert reason in (why_not(port) or "")


def test_ports_that_never_work_are_skipped() -> None:
    assert next_free(6664) >= 6670
    assert next_free(65535) >= 1024
