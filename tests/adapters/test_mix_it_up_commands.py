"""Running commands in Mix It Up, with a stand-in for its Developer API."""

import asyncio
import socket
from collections.abc import Coroutine, Iterator
from typing import Any

import pytest

from chat_beast.adapters.mix_it_up import MixItUp
from chat_beast.core.rules import Command, CommandError
from dummy_mix_it_up import DummyMixItUp, command

RED_LIGHTS = Command(id="00000000-0000-0000-0000-000000000001", name="Red lights")
OFF = Command(id="00000000-0000-0000-0000-000000000004", name="Turned off")
GONE = Command(id="00000000-0000-0000-0000-000000000099", name="Gone")


@pytest.fixture
def dummy() -> Iterator[DummyMixItUp]:
    with DummyMixItUp(port=0).running() as dummy:
        yield dummy


@pytest.fixture
def mix_it_up(dummy: DummyMixItUp) -> MixItUp:
    return MixItUp("http://localhost:8420", dummy.address)


def problem(call: Coroutine[Any, Any, object]) -> str:
    with pytest.raises(CommandError) as error:
        asyncio.run(call)
    return str(error.value)


def test_values_arrive_unchanged_and_start_with_beast(
    mix_it_up: MixItUp, dummy: DummyMixItUp
) -> None:
    text = 'RUN! It\'s "furious" & 100% 🤖 $username'
    asyncio.run(mix_it_up.run_command(RED_LIGHTS, {"new": "angry", "message": text, "empty": ""}))
    assert dummy.runs == [
        ("Red lights", {"beastnew": "angry", "beastmessage": text, "beastempty": ""})
    ]


def test_only_commands_that_suit_rules_are_offered(mix_it_up: MixItUp, dummy: DummyMixItUp) -> None:
    dummy.commands.append(command(7, "a small one"))
    offered = asyncio.run(mix_it_up.available_commands())
    names = [command.name for command in offered]
    assert names == ["a small one", "Beast reacts", "Lights off", "Red lights", "Turned off"]
    assert RED_LIGHTS in offered


def test_a_command_that_is_gone_or_turned_off(mix_it_up: MixItUp, dummy: DummyMixItUp) -> None:
    assert problem(mix_it_up.run_command(GONE, {})) == '"Gone" no longer exists in Mix It Up.'
    assert problem(mix_it_up.run_command(OFF, {})) == '"Turned off" is turned off in Mix It Up.'
    assert dummy.runs == []


def test_a_connection_can_be_checked(mix_it_up: MixItUp) -> None:
    asyncio.run(mix_it_up.check())


def test_mix_it_up_is_not_running() -> None:
    with socket.create_server(("127.0.0.1", 0)) as taken:
        port = taken.getsockname()[1]
    mix_it_up = MixItUp("http://localhost:8420", f"http://localhost:{port}")
    expected = "Mix It Up isn't running, or its Developer API is turned off."
    assert problem(mix_it_up.check()) == expected
    assert problem(mix_it_up.available_commands()) == expected
    assert problem(mix_it_up.run_command(RED_LIGHTS, {})) == expected


def test_an_answer_that_makes_no_sense(mix_it_up: MixItUp, dummy: DummyMixItUp) -> None:
    dummy.commands[0] = {"ID": RED_LIGHTS.id}
    expected = "Mix It Up gave an answer that Chat Beast doesn't understand."
    assert problem(mix_it_up.available_commands()) == expected
    assert problem(mix_it_up.run_command(RED_LIGHTS, {})) == expected
