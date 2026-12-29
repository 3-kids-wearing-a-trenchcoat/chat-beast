import pytest
from pydantic import TypeAdapter, ValidationError

from chat_beast.core.events import Amount, EventKind, StandardEvent, User
from chat_beast.core.requests import Request
from chat_beast.core.triggers import (
    CheerTrigger,
    EmotesTrigger,
    RedeemTrigger,
    TriggerSettings,
)

ANN = User(id="1", name="Ann")
EMOTES = EmotesTrigger(
    type="emotes",
    lasts_seconds=30,
    emotes={"PogChamp": "happy", "BabyRage": "angry"},
)
WORDS = EmotesTrigger(
    type="emotes",
    lasts_seconds=30,
    emotes={
        "happy": "happy",
        "Angry": "angry",
        "sleep": "sleepy",
        "!sleep": "awake",
        ":D": "awake",
    },
    ignore_case_and_punctuation=True,
)
REDEEM = RedeemTrigger(type="redeem", lasts_seconds=120, reward="Make it angry", value="angry")


def chat(text: str | None = None, emotes: tuple[str, ...] = ()) -> StandardEvent:
    return StandardEvent(kind="chat", platform="twitch", user=ANN, text=text, emotes=emotes)


def asked_value(event: StandardEvent) -> str | None:
    request = EMOTES.match(event)
    return request.value if request else None


def test_the_last_linked_emote_counts() -> None:
    assert asked_value(chat(emotes=("PogChamp", "BabyRage"))) == "angry"
    assert asked_value(chat(emotes=("BabyRage", "PogChamp", "Kappa"))) == "happy"


def test_a_message_without_linked_emotes_asks_for_nothing() -> None:
    assert asked_value(chat("hello there")) is None
    assert asked_value(chat(emotes=("Kappa",))) is None
    assert asked_value(chat()) is None


def test_words_are_used_when_the_bot_lists_no_emotes() -> None:
    assert asked_value(chat("wow BabyRage nice PogChamp ok")) == "happy"


def test_words_count_beside_the_listed_emotes() -> None:
    assert asked_value(chat("Kappa BabyRage", emotes=("Kappa",))) == "angry"
    assert asked_value(chat("PogChamp BabyRage", emotes=("PogChamp",))) == "angry"
    assert asked_value(chat("BabyRage PogChamp", emotes=("BabyRage",))) == "happy"


def test_only_whole_words_with_the_same_case_count() -> None:
    assert asked_value(chat("PogChamps pogchamp", emotes=("Kappa",))) is None


def test_listed_emotes_count_when_the_text_writes_them_differently() -> None:
    assert asked_value(chat("[emote:123:BabyRage]", emotes=("BabyRage",))) == "angry"


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("so HAPPY!!", "happy"),
        ("«Happy», he said", "happy"),
        ("happy😀", "happy"),
        ("unhappy", None),
        ("happy-go-lucky", None),
        ("happy2", None),
        ("Happy, then angry.", "angry"),
        ("sleep!", "sleepy"),
        ("!Sleep", "awake"),
        ("(!sleep!)", "awake"),
        ("wow :D!", "awake"),
        ("...", None),
    ],
)
def test_capital_letters_and_punctuation_can_be_ignored(text: str, value: str | None) -> None:
    request = WORDS.match(chat(text))
    assert (request.value if request else None) == value


def test_listed_emotes_can_ignore_capital_letters_too() -> None:
    request = WORDS.match(chat(emotes=("HAPPY",)))
    assert request is not None and request.value == "happy"


def test_words_that_only_differ_in_capital_letters_need_them() -> None:
    fields = {"type": "emotes", "lasts_seconds": 5, "emotes": {"LUL": "happy", "lul": "sad"}}
    EmotesTrigger.model_validate(fields)
    with pytest.raises(ValidationError, match='"lul" is listed twice'):
        EmotesTrigger.model_validate({**fields, "ignore_case_and_punctuation": True})


def test_emotes_only_count_in_chat() -> None:
    event = StandardEvent(kind="cheer", user=ANN, emotes=("PogChamp",))
    assert EMOTES.match(event) is None


def test_a_request_carries_what_the_trigger_sets() -> None:
    request = EMOTES.match(chat(emotes=("PogChamp",)))
    assert request == Request("happy", 30, ("twitch", "id", "1"))


def test_a_redeem_matches_by_reward_name() -> None:
    request = REDEEM.match(StandardEvent(kind="redeem", reward=" make it ANGRY "))
    assert request == Request("angry", 120)


def test_other_events_do_not_match_a_redeem() -> None:
    assert REDEEM.match(StandardEvent(kind="redeem", reward="Hydrate")) is None
    assert REDEEM.match(StandardEvent(kind="redeem")) is None
    assert REDEEM.match(StandardEvent(kind="chat", reward="Make it angry")) is None


def fires(event: StandardEvent, type: str, **conditions: object) -> bool:
    fields = {"type": type, "value": "happy", "lasts_seconds": 5, **conditions}
    trigger: TriggerSettings = TypeAdapter(TriggerSettings).validate_python(fields)
    return trigger.match(event) == Request("happy", 5)


def with_amount(kind: EventKind, value: float, unit: str) -> StandardEvent:
    return StandardEvent(kind=kind, amount=Amount(value=value, unit=unit))


@pytest.mark.parametrize("kind", ["cheer", "raid", "donation", "sub", "follow"])
def test_without_conditions_every_event_of_the_kind_counts(kind: EventKind) -> None:
    assert fires(StandardEvent(kind=kind), kind)
    assert fires(with_amount(kind, 1, "anything"), kind)
    assert not fires(StandardEvent(kind="chat"), kind)


@pytest.mark.parametrize(
    ("kind", "unit", "conditions"),
    [
        ("cheer", "bits", {"minimum_bits": 100}),
        ("raid", "viewers", {"minimum_viewers": 100}),
    ],
)
def test_a_minimum_needs_enough_of_the_right_unit(
    kind: EventKind, unit: str, conditions: dict[str, object]
) -> None:
    assert fires(with_amount(kind, 100, unit), kind, **conditions)
    assert not fires(with_amount(kind, 99.9, unit), kind, **conditions)
    assert not fires(with_amount(kind, 100, "EUR"), kind, **conditions)
    assert not fires(StandardEvent(kind=kind), kind, **conditions)


@pytest.mark.parametrize(("kind", "unit"), [("cheer", "bits"), ("raid", "viewers")])
def test_a_maximum_leaves_larger_amounts_to_other_triggers(kind: EventKind, unit: str) -> None:
    up_to = {f"maximum_{unit}": 999}
    between = {**up_to, f"minimum_{unit}": 100}
    results = [
        (
            fires(with_amount(kind, value, unit), kind, **up_to),
            fires(with_amount(kind, value, unit), kind, **between),
        )
        for value in (1, 99, 100, 999, 1000)
    ]
    assert results == [(True, False), (True, False), (True, True), (True, True), (False, False)]
    assert not fires(StandardEvent(kind=kind), kind, **up_to)


def test_a_maximum_below_the_minimum_is_a_mistake() -> None:
    with pytest.raises(ValidationError, match="at least as much as the minimum"):
        fires(StandardEvent(kind="cheer"), "cheer", minimum_bits=100, maximum_bits=99)
    assert fires(with_amount("cheer", 100, "bits"), "cheer", minimum_bits=100, maximum_bits=100)


@pytest.mark.parametrize("unit", [None, "USD", "EUR"])
def test_every_donation_counts_the_same(unit: str | None) -> None:
    for value in (0.01, 1000):
        donation = StandardEvent(kind="donation", amount=Amount(value=value, unit=unit))
        assert fires(donation, "donation")


def test_a_custom_event_matches_by_name() -> None:
    assert fires(StandardEvent(kind="custom", name=" DANCE "), "custom", name="Dance")
    assert not fires(StandardEvent(kind="custom", name="sing"), "custom", name="Dance")
    assert not fires(StandardEvent(kind="custom"), "custom", name="Dance")


@pytest.mark.parametrize(
    "conditions",
    [
        {"type": "redeem", "reward": "Make it angry"},
        {"type": "cheer"},
        {"type": "cheer", "minimum_bits": 500},
        {"type": "cheer", "maximum_bits": 50},
        {"type": "cheer", "maximum_bits": 500},
        {"type": "cheer", "minimum_bits": 200, "maximum_bits": 500},
        {"type": "raid"},
        {"type": "raid", "minimum_viewers": 50},
        {"type": "donation"},
        {"type": "sub"},
        {"type": "follow"},
        {"type": "custom", "name": "boss fight"},
    ],
)
def test_an_example_fires_its_trigger(conditions: dict[str, object]) -> None:
    settings = {"value": "happy", "lasts_seconds": 5, **conditions}
    trigger = TypeAdapter[TriggerSettings](TriggerSettings).validate_python(settings)
    [example] = trigger.examples()
    assert trigger.match(example) == Request("happy", 5)


def test_there_is_an_example_for_each_emote() -> None:
    requests = [EMOTES.match(example) for example in EMOTES.examples()]
    assert requests == [Request("happy", 30), Request("angry", 30)]


@pytest.mark.parametrize(
    ("general", "specific", "both_ways"),
    [
        ({"type": "cheer"}, {"type": "cheer", "minimum_bits": 100}, False),
        ({"type": "cheer", "maximum_bits": 100}, {"type": "cheer", "maximum_bits": 50}, False),
        (
            {"type": "cheer", "minimum_bits": 5},
            {"type": "cheer", "minimum_bits": 9, "maximum_bits": 20},
            False,
        ),
        ({"type": "raid", "minimum_viewers": 5}, {"type": "raid", "minimum_viewers": 9}, False),
        ({"type": "donation"}, {"type": "donation"}, True),
        ({"type": "redeem", "reward": "Hug"}, {"type": "redeem", "reward": "hug "}, True),
        ({"type": "custom", "name": "Boss"}, {"type": "custom", "name": "boss"}, True),
        ({"type": "sub"}, {"type": "sub"}, True),
        ({"type": "follow"}, {"type": "follow"}, True),
    ],
)
def test_a_general_trigger_includes_a_specific_one(
    general: dict[str, object], specific: dict[str, object], both_ways: bool
) -> None:
    shared = {"value": "happy", "lasts_seconds": 5}
    adapter: TypeAdapter[TriggerSettings] = TypeAdapter(TriggerSettings)
    first = adapter.validate_python({**shared, **general})
    second = adapter.validate_python({**shared, **specific})
    assert first.includes(second)
    assert second.includes(first) == both_ways
    assert not first.includes(EMOTES)
    assert not EMOTES.includes(first)


def test_different_names_do_not_include_each_other() -> None:
    assert not REDEEM.includes(REDEEM.model_copy(update={"reward": "Hug"}))


def test_amounts_that_only_overlap_do_not_include_each_other() -> None:
    small = CheerTrigger(type="cheer", lasts_seconds=5, value="happy", maximum_bits=999)
    large = CheerTrigger(type="cheer", lasts_seconds=5, value="happy", minimum_bits=500)
    assert not small.includes(large)
    assert not large.includes(small)


def test_emotes_include_a_part_of_them() -> None:
    fewer = EMOTES.model_copy(update={"emotes": {"PogChamp": "angry"}})
    assert EMOTES.includes(fewer)
    assert not fewer.includes(EMOTES)


def test_ignoring_capital_letters_includes_the_exact_words() -> None:
    exact = WORDS.model_copy(update={"ignore_case_and_punctuation": None})
    shouted = exact.model_copy(update={"emotes": {"HAPPY!": "happy"}})
    assert WORDS.includes(exact)
    assert WORDS.includes(shouted)
    assert not exact.includes(WORDS)
    assert not exact.includes(shouted)
