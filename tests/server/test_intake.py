import pytest

from chat_beast.core.events import Amount, StandardEvent, User
from chat_beast.server.intake import MAX_LENGTH, InvalidEvent, parse_event


def test_every_field_is_understood() -> None:
    event = parse_event(
        {
            "schema": "1",
            "kind": "redeem",
            "platform": "twitch",
            "user_id": "12345",
            "user": "SomeViewer",
            "text": "make it angry, pls",
            "emotes": "PogChamp, BabyRage,",
            "amount": "500",
            "unit": "points",
            "reward": "Make it angry",
            "name": "my event",
            "color": "red",
        }
    )
    assert event == StandardEvent(
        kind="redeem",
        platform="twitch",
        user=User(id="12345", name="SomeViewer"),
        text="make it angry, pls",
        emotes=("PogChamp", "BabyRage"),
        amount=Amount(value=500, unit="points"),
        reward="Make it angry",
        name="my event",
        extras={"color": "red"},
    )


def test_empty_values_count_as_missing() -> None:
    event = parse_event(
        {"kind": "chat", "user": "", "user_id": " ", "emotes": "", "amount": "", "unit": "bits"}
    )
    assert event == StandardEvent(kind="chat")


def test_a_donation_may_lack_its_currency() -> None:
    event = parse_event({"kind": "donation", "amount": "12.34"})
    assert event.amount == Amount(value=12.34, unit=None)


def test_long_values_are_cut_off() -> None:
    event = parse_event({"kind": "chat", "text": "a" * (MAX_LENGTH + 1), "other": "b" * 5000})
    assert event.text == "a" * MAX_LENGTH
    assert event.extras == {"other": "b" * MAX_LENGTH}


@pytest.mark.parametrize(
    ("query", "reason"),
    [
        ({}, "kind is missing"),
        ({"kind": ""}, "kind is missing"),
        ({"kind": "dance"}, "kind: Input should be 'chat', 'redeem'"),
        ({"kind": "cheer", "amount": "lots", "unit": "bits"}, "amount: .*valid number"),
        ({"kind": "cheer", "amount": "nan", "unit": "bits"}, "amount: .*finite number"),
        ({"kind": "cheer", "amount": "100"}, "unit is missing"),
        ({"kind": "chat", "schema": "2"}, "schema: "),
    ],
)
def test_invalid_events_are_rejected_with_a_reason(query: dict[str, str], reason: str) -> None:
    with pytest.raises(InvalidEvent, match=reason):
        parse_event(query)
