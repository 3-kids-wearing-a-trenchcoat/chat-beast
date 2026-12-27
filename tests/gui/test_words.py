import pytest

from chat_beast.core.editing import make_rule, make_trigger
from chat_beast.core.events import Amount, StandardEvent
from chat_beast.core.requests import Request
from chat_beast.gui.words import describe_event, describe_request, describe_rule, describe_trigger


@pytest.mark.parametrize(
    ("event", "words"),
    [
        (StandardEvent(kind="chat", text="wow PogChamp", emotes=("PogChamp",)), "wow PogChamp"),
        (StandardEvent(kind="chat", emotes=("PogChamp", "Kappa")), "PogChamp Kappa"),
        (StandardEvent(kind="redeem", reward="Make it angry"), "Make it angry"),
        (StandardEvent(kind="custom", name="boss fight"), "boss fight"),
        (StandardEvent(kind="raid", amount=Amount(value=1500, unit="viewers")), "1,500 viewers"),
        (StandardEvent(kind="donation", amount=Amount(value=7.5, unit="EUR")), "7.50 EUR"),
        (StandardEvent(kind="donation", amount=Amount(value=5)), "5 (the currency is missing)"),
    ],
)
def test_events_are_described_by_what_matters(event: StandardEvent, words: str) -> None:
    assert describe_event(event) == f"{event.kind.capitalize()}: {words}"


def test_an_event_without_details_is_just_its_kind() -> None:
    assert describe_event(StandardEvent(kind="follow")) == "Follow"
    assert describe_event(StandardEvent(kind="chat")) == "Chat"


def test_requests_say_what_and_for_how_long() -> None:
    assert describe_request(Request("angry", 120)) == "angry for 2 min"
    assert describe_request(Request("happy", 90)) == "happy for 90 s"
    assert describe_request(Request("surprised", 0.5)) == "surprised for 0.50 s"


@pytest.mark.parametrize(
    ("fields", "sentence"),
    [
        ({"type": "raid", "minimum_viewers": 10}, "Raid of 10+ viewers → happy for 5 s"),
        ({"type": "raid"}, "Any raid → happy for 5 s"),
        ({"type": "cheer", "minimum_bits": 1000}, "Cheer of 1,000+ Bits → happy for 5 s"),
        ({"type": "cheer", "maximum_bits": 999}, "Cheer of up to 999 Bits → happy for 5 s"),
        (
            {"type": "cheer", "minimum_bits": 100, "maximum_bits": 999},
            "Cheer of 100 to 999 Bits → happy for 5 s",
        ),
        (
            {"type": "donation", "minimum_amount": 2.5, "currency": "EUR"},
            "Donation of 2.50+ EUR → happy for 5 s",
        ),
        ({"type": "redeem", "reward": "Hug"}, 'Redeem "Hug" → happy for 5 s'),
        ({"type": "custom", "name": "boss"}, 'Custom event "boss" → happy for 5 s'),
        ({"type": "sub"}, "Any sub → happy for 5 s"),
        ({"type": "follow"}, "Any follow → happy for 5 s"),
    ],
)
def test_triggers_read_like_a_sentence(fields: dict[str, object], sentence: str) -> None:
    shared = {"value": "happy", "lasts_seconds": 5}
    assert describe_trigger(make_trigger({**shared, **fields})) == sentence


def test_an_emote_trigger_lists_each_mood_once() -> None:
    trigger = {"type": "emotes", "lasts_seconds": 60}
    emotes = {"PogChamp": "happy", "BabyRage": "angry", "SeemsGood": "happy"}
    one = make_trigger({**trigger, "emotes": {"PogChamp": "happy"}})
    assert describe_trigger(one) == "Emote PogChamp → happy for 1 min"
    more = make_trigger({**trigger, "emotes": emotes})
    assert describe_trigger(more) == "3 emotes → happy, angry for 1 min"


@pytest.mark.parametrize(
    ("old", "new", "change"),
    [
        (None, None, "changes"),
        (None, "angry", "becomes angry"),
        ("angry", None, "stops being angry"),
        ("sleepy", "angry", "goes from sleepy to angry"),
    ],
)
def test_rules_read_like_a_sentence(old: str | None, new: str | None, change: str) -> None:
    data = {
        "when": {"type": "trait_changed", "trait": "mood", "old": old, "new": new},
        "do": {"type": "run_command", "command": {"id": "1", "name": "Red lights"}},
    }
    sentence = f'When the mood {change}, run "Red lights"'
    assert describe_rule(make_rule(data)) == sentence
    limited = make_rule({**data, "cooldown_seconds": 120})
    assert describe_rule(limited) == f"{sentence}, at most once every 2 min"
