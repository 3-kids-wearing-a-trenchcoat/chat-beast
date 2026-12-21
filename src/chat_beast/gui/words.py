"""Describes events and what they do, in words meant for the streamer."""

from chat_beast.core.events import Amount, StandardEvent
from chat_beast.core.overrides import Override
from chat_beast.core.requests import Request


def describe_event(event: StandardEvent) -> str:
    """What happened, e.g. "Raid: 10 viewers"."""
    kind = event.kind.capitalize()
    details = {
        "chat": event.text or " ".join(event.emotes),
        "redeem": event.reward,
        "custom": event.name,
    }
    detail = details.get(event.kind) or (_amount(event.amount) if event.amount else None)
    return f"{kind}: {detail}" if detail else kind


def describe_action(action: Request | Override) -> str:
    """What a trigger does, e.g. "angry for 2 min (high priority)"."""
    if isinstance(action, Override):
        note = "override"
    else:
        note = f"{action.priority.name.lower()} priority"
    return f"{action.value} for {_duration(action.lifetime)} ({note})"


def _amount(amount: Amount) -> str:
    return f"{_number(amount.value)} {amount.unit}"


def _duration(seconds: float) -> str:
    if seconds >= 60 and seconds % 60 == 0:
        return f"{_number(seconds / 60)} min"
    return f"{_number(seconds)} s"


def _number(value: float) -> str:
    return f"{value:,.2f}".removesuffix(".00")
