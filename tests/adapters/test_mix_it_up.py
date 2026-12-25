import json
from urllib.parse import parse_qs, parse_qsl, urlsplit

import pytest

from chat_beast.adapters.mix_it_up import GENERIC, TWITCH, EventCommand, MixItUp

ALL = [*TWITCH, *(command for command in GENERIC if command not in TWITCH)]


@pytest.fixture
def mix_it_up() -> MixItUp:
    return MixItUp("http://localhost:8420")


@pytest.mark.parametrize("value", ["$message", " $message ", "$donationcurrency", "$arg1text"])
def test_values_mix_it_up_left_unfilled_are_dropped(mix_it_up: MixItUp, value: str) -> None:
    assert mix_it_up.receive({"kind": "chat", "text": value}) == {"kind": "chat"}


@pytest.mark.parametrize(
    "value", ["$", "$5", "$message hi", "hi $message", "US$", "$a$b", "$12.34"]
)
def test_other_values_with_a_dollar_sign_are_kept(mix_it_up: MixItUp, value: str) -> None:
    assert mix_it_up.receive({"kind": "chat", "text": value}) == {"kind": "chat", "text": value}


def test_the_platform_is_always_written_the_same_way(mix_it_up: MixItUp) -> None:
    assert mix_it_up.receive({"platform": "Twitch"}) == {"platform": "twitch"}


def test_it_remembers_when_a_labeled_event_arrived(mix_it_up: MixItUp) -> None:
    assert mix_it_up.receive({"kind": "sub", "label": "twitch-gift"}) == {"kind": "sub"}
    assert mix_it_up.last_received.keys() == {"twitch-gift"}


def test_other_labels_are_left_alone(mix_it_up: MixItUp) -> None:
    query = {"kind": "sub", "label": "mine"}
    assert mix_it_up.receive(query) == query
    assert not mix_it_up.last_received


def test_it_notices_when_both_versions_of_an_event_arrive(mix_it_up: MixItUp) -> None:
    for label in ("chat", "redeem", "twitch-follow", "generic-raid", "twitch-sub"):
        mix_it_up.receive({"label": label})
    assert mix_it_up.in_both_versions() == set()
    mix_it_up.receive({"label": "generic-follow"})
    assert mix_it_up.in_both_versions() == {"twitch-follow", "generic-follow"}


def test_every_event_has_its_own_label_file_name_and_number() -> None:
    assert len(TWITCH) == len(GENERIC) == 10
    assert len(ALL) == 16
    assert len({command.label for command in ALL}) == 16
    assert len({command.file_name for command in ALL}) == 16
    assert len({command.number for command in ALL}) == 16


@pytest.mark.parametrize("command", ALL, ids=lambda command: command.label)
def test_an_event_without_any_values_is_still_labeled(
    mix_it_up: MixItUp, command: EventCommand
) -> None:
    """Mix It Up sends the URL as it is when it has no values at all."""
    url = urlsplit(mix_it_up.url(command))
    assert (url.scheme, url.netloc, url.path) == ("http", "localhost:8420", "/event")
    # Whatever isn't filled in is dropped, except for the unit, which some URLs give.
    left = mix_it_up.receive(dict(parse_qsl(url.query, strict_parsing=True)))
    assert left.keys() <= {"kind", "unit"}
    assert left["kind"] == command.kind
    assert mix_it_up.last_received.keys() == {command.label}


def test_a_file_sends_the_event_to_the_beast(mix_it_up: MixItUp) -> None:
    [follow] = [command for command in TWITCH if command.kind == "follow"]
    content = json.loads(mix_it_up.file(follow))
    assert (content["Name"], content["EventType"]) == ("Twitch Channel Followed", 210)
    [action] = content["Actions"]
    assert action["Url"] == mix_it_up.url(follow)
    assert parse_qs(urlsplit(action["Url"]).query) == {
        "kind": ["follow"],
        "platform": ["$streamingplatform"],
        "user_id": ["$userid"],
        "user": ["$username"],
        "label": ["twitch-follow"],
    }
