from chat_beast.core.events import StandardEvent, User
from chat_beast.core.requests import Priority
from chat_beast.core.triggers import EmotesTrigger, RedeemTrigger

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


def test_emotes_only_count_in_chat() -> None:
    event = StandardEvent(kind="cheer", user=ANN, emotes=("PogChamp",))
    assert EMOTES.match(event) is None


def test_a_request_carries_what_the_trigger_sets() -> None:
    request = EMOTES.match(chat(emotes=("PogChamp",)))
    assert request is not None
    assert (request.priority, request.lifetime) == (Priority.LOW, 30)
    assert request.requester == ("twitch", "id", "1")


def test_a_redeem_matches_by_reward_name() -> None:
    request = REDEEM.match(StandardEvent(kind="redeem", user=ANN, reward=" make it ANGRY "))
    assert request is not None
    assert (request.value, request.priority) == ("angry", Priority.HIGH)


def test_other_events_do_not_match_a_redeem() -> None:
    assert REDEEM.match(StandardEvent(kind="redeem", reward="Hydrate")) is None
    assert REDEEM.match(StandardEvent(kind="redeem")) is None
    assert REDEEM.match(StandardEvent(kind="chat", reward="Make it angry")) is None
