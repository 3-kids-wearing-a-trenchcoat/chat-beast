import pytest
from pydantic import ValidationError

from chat_beast.core.events import Amount, StandardEvent, User


def test_only_the_kind_is_required() -> None:
    assert StandardEvent(kind="follow").requester is None


def test_the_documented_example_is_valid() -> None:
    event = StandardEvent.model_validate(
        {
            "schema": 1,
            "kind": "redeem",
            "platform": "twitch",
            "user": {"id": "12345", "name": "SomeViewer"},
            "text": "make it angry pls",
            "emotes": ["PogChamp"],
            "amount": {"value": 500, "unit": "points"},
            "reward": "Make it angry",
            "extras": {"key": "value"},
        }
    )
    assert event.amount == Amount(value=500, unit="points")


def test_an_unknown_kind_is_invalid() -> None:
    with pytest.raises(ValidationError):
        StandardEvent.model_validate({"kind": "dance"})


def test_a_requester_is_identified_by_platform_and_id_then_name() -> None:
    def requester(platform: str | None, user: User) -> object:
        return StandardEvent(kind="chat", platform=platform, user=user).requester

    assert requester("twitch", User(id="1", name="Ann")) == requester("twitch", User(id="1"))
    assert requester("twitch", User(id="1")) != requester("kick", User(id="1"))
    assert requester(None, User(name="Ann")) == requester(None, User(name="ann"))
    assert requester(None, User(name="1")) != requester(None, User(id="1"))
    assert requester(None, User()) is None
