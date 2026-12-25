import pytest
from pydantic import TypeAdapter, ValidationError

from chat_beast.core.events import Amount, EventKind, StandardEvent, User
from chat_beast.core.overrides import Override
from chat_beast.core.requests import Priority, Request
from chat_beast.core.triggers import (
    DonationTrigger,
    EmotesTrigger,
    Group,
    RedeemTrigger,
    TriggerSettings,
)

ANN = User(id="1", name="Ann")
EMOTES = EmotesTrigger(
    type="emotes",
    trait="mood",
    lasts_seconds=30,
    emotes={"PogChamp": "happy", "BabyRage": "angry"},
)
REDEEM = RedeemTrigger(
    type="redeem", trait="mood", lasts_seconds=120, reward="Make it angry", value="angry"
)


def chat(text: str | None = None, emotes: tuple[str, ...] = ()) -> StandardEvent:
    return StandardEvent(kind="chat", platform="twitch", user=ANN, text=text, emotes=emotes)


def asked_value(event: StandardEvent) -> str | None:
    action = EMOTES.match(event)
    return action.value if action else None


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


def test_emotes_only_count_in_chat() -> None:
    event = StandardEvent(kind="cheer", user=ANN, emotes=("PogChamp",))
    assert EMOTES.match(event) is None


def test_a_request_carries_what_the_trigger_sets() -> None:
    request = EMOTES.match(chat(emotes=("PogChamp",)))
    assert request == Request("happy", Priority.LOW, 30, ("twitch", "id", "1"))


def test_any_trigger_can_send_an_override_instead() -> None:
    trigger = EMOTES.model_copy(update={"action": "override"})
    assert trigger.match(chat(emotes=("PogChamp",))) == Override("happy", 30)


def test_a_redeem_matches_by_reward_name() -> None:
    request = REDEEM.match(StandardEvent(kind="redeem", reward=" make it ANGRY "))
    assert request == Request("angry", Priority.HIGH, 120)


def test_other_events_do_not_match_a_redeem() -> None:
    assert REDEEM.match(StandardEvent(kind="redeem", reward="Hydrate")) is None
    assert REDEEM.match(StandardEvent(kind="redeem")) is None
    assert REDEEM.match(StandardEvent(kind="chat", reward="Make it angry")) is None


def fires(event: StandardEvent, type: str, **conditions: object) -> bool:
    fields = {"type": type, "trait": "mood", "value": "happy", "lasts_seconds": 5, **conditions}
    trigger: TriggerSettings = TypeAdapter(TriggerSettings).validate_python(fields)
    return trigger.match(event) == Request("happy", Priority.HIGH, 5)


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
        ("donation", "USD", {"minimum_amount": 100, "currency": "usd"}),
    ],
)
def test_a_minimum_needs_enough_of_the_right_unit(
    kind: EventKind, unit: str, conditions: dict[str, object]
) -> None:
    assert fires(with_amount(kind, 100, unit), kind, **conditions)
    assert not fires(with_amount(kind, 99.9, unit), kind, **conditions)
    assert not fires(with_amount(kind, 100, "EUR"), kind, **conditions)
    assert not fires(StandardEvent(kind=kind), kind, **conditions)


def test_a_donation_without_its_currency_reaches_no_minimum() -> None:
    donation = StandardEvent(kind="donation", amount=Amount(value=100))
    assert fires(donation, "donation")
    assert not fires(donation, "donation", minimum_amount=5, currency="USD")


def test_a_custom_event_matches_by_name() -> None:
    assert fires(StandardEvent(kind="custom", name=" DANCE "), "custom", name="Dance")
    assert not fires(StandardEvent(kind="custom", name="sing"), "custom", name="Dance")
    assert not fires(StandardEvent(kind="custom"), "custom", name="Dance")


@pytest.mark.parametrize("conditions", [{"minimum_amount": 5}, {"currency": "USD"}])
def test_a_donations_minimum_and_currency_need_each_other(conditions: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="minimum_amount and currency need each other"):
        fires(StandardEvent(kind="donation"), "donation", **conditions)


@pytest.mark.parametrize(
    "conditions",
    [
        {"type": "redeem", "reward": "Make it angry"},
        {"type": "cheer"},
        {"type": "cheer", "minimum_bits": 500},
        {"type": "raid"},
        {"type": "raid", "minimum_viewers": 50},
        {"type": "donation"},
        {"type": "donation", "minimum_amount": 7.5, "currency": "EUR"},
        {"type": "sub"},
        {"type": "follow"},
        {"type": "custom", "name": "boss fight"},
    ],
)
def test_an_example_fires_its_trigger(conditions: dict[str, object]) -> None:
    settings = {"trait": "mood", "value": "happy", "lasts_seconds": 5, **conditions}
    trigger = TypeAdapter[TriggerSettings](TriggerSettings).validate_python(settings)
    [example] = trigger.examples()
    assert trigger.match(example) == Request("happy", Priority.HIGH, 5)


def test_there_is_an_example_for_each_emote() -> None:
    actions = [EMOTES.match(example) for example in EMOTES.examples()]
    assert actions == [Request("happy", Priority.LOW, 30), Request("angry", Priority.LOW, 30)]


def test_a_trigger_belongs_to_the_group_of_what_it_does() -> None:
    assert EMOTES.group is Group.LOW
    assert REDEEM.group is Group.HIGH
    assert EMOTES.model_copy(update={"priority": Priority.HIGH}).group is Group.HIGH
    assert REDEEM.model_copy(update={"action": "override"}).group is Group.OVERRIDES


@pytest.mark.parametrize(
    ("general", "specific", "both_ways"),
    [
        ({"type": "cheer"}, {"type": "cheer", "minimum_bits": 100}, False),
        ({"type": "raid", "minimum_viewers": 5}, {"type": "raid", "minimum_viewers": 9}, False),
        (
            {"type": "donation"},
            {"type": "donation", "minimum_amount": 5, "currency": "USD"},
            False,
        ),
        (
            {"type": "donation", "minimum_amount": 5, "currency": "usd"},
            {"type": "donation", "minimum_amount": 5, "currency": "USD"},
            True,
        ),
        ({"type": "redeem", "reward": "Hug"}, {"type": "redeem", "reward": "hug "}, True),
        ({"type": "custom", "name": "Boss"}, {"type": "custom", "name": "boss"}, True),
        ({"type": "sub"}, {"type": "sub"}, True),
        ({"type": "follow"}, {"type": "follow"}, True),
    ],
)
def test_a_general_trigger_includes_a_specific_one(
    general: dict[str, object], specific: dict[str, object], both_ways: bool
) -> None:
    shared = {"trait": "mood", "value": "happy", "lasts_seconds": 5}
    adapter: TypeAdapter[TriggerSettings] = TypeAdapter(TriggerSettings)
    first = adapter.validate_python({**shared, **general})
    second = adapter.validate_python({**shared, **specific})
    assert first.includes(second)
    assert second.includes(first) == both_ways
    assert not first.includes(EMOTES)
    assert not EMOTES.includes(first)


def test_different_currencies_and_names_do_not_include_each_other() -> None:
    dollars = DonationTrigger(
        type="donation",
        trait="mood",
        lasts_seconds=5,
        value="happy",
        minimum_amount=5,
        currency="USD",
    )
    assert not dollars.includes(dollars.model_copy(update={"currency": "EUR"}))
    assert not REDEEM.includes(REDEEM.model_copy(update={"reward": "Hug"}))


def test_emotes_include_a_part_of_them() -> None:
    fewer = EMOTES.model_copy(update={"emotes": {"PogChamp": "angry"}})
    assert EMOTES.includes(fewer)
    assert not fewer.includes(EMOTES)
