from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from chat_beast.config import IMAGES_FOLDER, copy_sample, load_beast
from chat_beast.core.beast import Beast
from chat_beast.core.history import RejectedEvent
from chat_beast.server import Runner, create_app

ADDRESS = "http://localhost:8420"
STATE = "ws://localhost:8420/beast/state"  # The test client ignores its base URL for WebSockets.
REDEEM = {"kind": "redeem", "user": "Ann", "reward": "Make it angry"}


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    folder = tmp_path / "beast"
    copy_sample(folder)
    return folder


@pytest.fixture
def runner(folder: Path) -> Runner:
    return Runner(Beast(load_beast(folder)))


@pytest.fixture
def client(folder: Path, runner: Runner) -> Iterator[TestClient]:
    app = create_app(folder / IMAGES_FOLDER, runner)
    with TestClient(app, base_url=ADDRESS) as client:
        yield client


def test_a_valid_event_is_accepted(client: TestClient) -> None:
    response = client.get("/event", params=REDEEM)
    assert (response.status_code, response.json()) == (202, {"status": "accepted"})


def test_an_invalid_event_gets_a_reason_and_changes_nothing(client: TestClient) -> None:
    with client.websocket_connect(STATE) as socket:
        assert socket.receive_json()["images"] == ["/images/neutral.svg"]
        response = client.get("/event", params={**REDEEM, "amount": "lots", "unit": "points"})
        assert response.status_code == 400
        assert response.json()["status"] == "rejected"
        assert "amount" in response.json()["reason"]
        client.get("/event", params={"kind": "redeem", "reward": "Put it to sleep"})
        assert socket.receive_json()["images"] == ["/images/sleepy.svg"]


def test_rejected_events_are_remembered(client: TestClient, runner: Runner) -> None:
    client.get("/event", params={"user": "Ann"})
    [rejected] = runner.history.newest(idle_chat=False)
    assert isinstance(rejected, RejectedEvent)
    assert (rejected.received, rejected.reason) == ("user=Ann", "kind is missing")


def test_an_adapter_can_translate_what_arrives(folder: Path, runner: Runner) -> None:
    app = create_app(folder / IMAGES_FOLDER, runner, lambda query: {**query, "kind": "redeem"})
    with TestClient(app, base_url=ADDRESS) as client:
        assert client.get("/event", params={"reward": "Hug"}).status_code == 202
        assert client.get("/event").status_code == 202


def test_the_overlay_gets_the_current_picture_and_every_change(client: TestClient) -> None:
    with client.websocket_connect(STATE) as socket:
        assert socket.receive_json()["images"] == ["/images/neutral.svg"]
        client.get("/event", params=REDEEM)
        assert socket.receive_json()["images"] == ["/images/angry.svg"]
    with client.websocket_connect(STATE) as socket:
        assert socket.receive_json()["images"] == ["/images/angry.svg"]


def test_the_overlay_is_told_where_the_beast_stands(client: TestClient) -> None:
    with client.websocket_connect(STATE) as socket:
        placement = {"height_percent": 35, "x_percent": 100, "y_percent": 100}
        assert socket.receive_json()["placement"] == placement


def test_only_the_images_of_the_beast_are_served(client: TestClient) -> None:
    image = client.get("/images/angry.svg")
    assert image.status_code == 200
    assert image.headers["content-type"].startswith("image/svg+xml")
    assert "sandbox" in image.headers["content-security-policy"]
    assert client.get("/images/other.svg").status_code == 404
    assert client.get("/images/..%2Fbeast.json").status_code == 404


def test_the_overlay_page_is_served(client: TestClient) -> None:
    for path in ("/beast", "/overlay/beast.js", "/overlay/beast.css"):
        assert client.get(path).status_code == 200


ALLOWED = [
    {},
    {"Host": "127.0.0.1:8420"},
    {"Host": "[::1]:8420"},
    {"Sec-Fetch-Site": "none"},
    {"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost:8420"},
]
REFUSED = [
    {"Host": "evil.example"},
    {"Host": "localhost.evil.example:8420"},
    {"Host": "["},
    {"Sec-Fetch-Site": "cross-site"},
    {"Sec-Fetch-Site": "same-site"},
    {"Origin": "https://evil.example"},
    {"Origin": "http://localhost:3000"},
    {"Origin": "null"},
]


@pytest.mark.parametrize("headers", ALLOWED)
def test_bots_and_the_streamers_own_pages_are_allowed(
    client: TestClient, headers: dict[str, str]
) -> None:
    assert client.get("/event", params=REDEEM, headers=headers).status_code == 202
    with client.websocket_connect(STATE, headers=headers) as socket:
        socket.receive_json()


@pytest.mark.parametrize("headers", REFUSED)
def test_other_websites_are_refused_everywhere(client: TestClient, headers: dict[str, str]) -> None:
    for path in ("/event?kind=chat", "/beast", "/images/angry.svg", "/overlay/beast.js"):
        assert client.get(path, headers=headers).status_code == 403
    with (
        pytest.raises(WebSocketDisconnect),
        client.websocket_connect(STATE, headers=headers),
    ):
        pass
