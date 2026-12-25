"""Turns the query of an event URL into a standard event (ADR 0011)."""

from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from chat_beast.core.events import StandardEvent

MAX_LENGTH = 1000
"""Longer values are cut off. Twitch chat messages have at most 500 characters."""

SAME_NAME = ("schema", "kind", "platform", "text", "reward", "name")
OTHER_FIELDS = ("user_id", "user", "emotes", "amount", "unit")


class InvalidEvent(Exception):
    """The event is rejected. The message says why."""


def parse_event(query: Mapping[str, str]) -> StandardEvent:
    given = {field: value[:MAX_LENGTH] for field, value in query.items() if value.strip()}
    if "kind" not in given:
        raise InvalidEvent("kind is missing")

    event: dict[str, Any] = {field: given[field] for field in SAME_NAME if field in given}
    if "schema" in event and event["schema"] == "1":
        event["schema"] = 1
    if "user_id" in given or "user" in given:
        event["user"] = {"id": given.get("user_id"), "name": given.get("user")}
    if "emotes" in given:
        names = (name.strip() for name in given["emotes"].split(","))
        event["emotes"] = [name for name in names if name]
    if "amount" in given:
        if "unit" not in given and given["kind"] != "donation":
            raise InvalidEvent("unit is missing: an amount needs one, such as points or bits")
        event["amount"] = {"value": given["amount"], "unit": given.get("unit")}
    event["extras"] = {
        field: value for field, value in given.items() if field not in SAME_NAME + OTHER_FIELDS
    }

    try:
        return StandardEvent.model_validate(event)
    except ValidationError as error:
        problems = (f"{problem['loc'][0]}: {problem['msg']}" for problem in error.errors())
        raise InvalidEvent("; ".join(problems)) from error
