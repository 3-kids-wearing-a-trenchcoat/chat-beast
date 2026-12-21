import pytest

from chat_beast.core.events import Amount, StandardEvent
from chat_beast.core.overrides import Override
from chat_beast.core.requests import Priority, Request
from chat_beast.gui.words import describe_action, describe_event


@pytest.mark.parametrize(
    ("event", "words"),
    [
        (StandardEvent(kind="chat", text="wow PogChamp", emotes=("PogChamp",)), "wow PogChamp"),
        (StandardEvent(kind="chat", emotes=("PogChamp", "Kappa")), "PogChamp Kappa"),
        (StandardEvent(kind="redeem", reward="Make it angry"), "Make it angry"),
        (StandardEvent(kind="custom", name="boss fight"), "boss fight"),
        (StandardEvent(kind="raid", amount=Amount(value=1500, unit="viewers")), "1,500 viewers"),
        (StandardEvent(kind="donation", amount=Amount(value=7.5, unit="EUR")), "7.50 EUR"),
    ],
)
def test_events_are_described_by_what_matters(event: StandardEvent, words: str) -> None:
    assert describe_event(event) == f"{event.kind.capitalize()}: {words}"


def test_an_event_without_details_is_just_its_kind() -> None:
    assert describe_event(StandardEvent(kind="follow")) == "Follow"
    assert describe_event(StandardEvent(kind="chat")) == "Chat"


def test_actions_say_what_for_how_long_and_how_strongly() -> None:
    assert (
        describe_action(Request("angry", Priority.HIGH, 120)) == "angry for 2 min (high priority)"
    )
    assert describe_action(Request("happy", Priority.LOW, 90)) == "happy for 90 s (low priority)"
    assert describe_action(Override("surprised", 0.5)) == "surprised for 0.50 s (override)"
