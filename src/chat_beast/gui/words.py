"""Describes events and what they do, in words meant for the streamer."""

from chat_beast.core.events import Amount, StandardEvent
from chat_beast.core.requests import Request
from chat_beast.core.rules import Rule, TraitChanged
from chat_beast.core.triggers import (
    CheerTrigger,
    CustomTrigger,
    DonationTrigger,
    EmotesTrigger,
    FollowTrigger,
    RaidTrigger,
    RedeemTrigger,
    SubTrigger,
    TriggerSettings,
)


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


def describe_request(request: Request) -> str:
    """What a trigger asks for, e.g. "angry for 2 min"."""
    return f"{request.value} for {_duration(request.lifetime)}"


def describe_trigger(trigger: TriggerSettings) -> str:
    """The whole trigger as a sentence, e.g. "Raid of 10+ viewers → surprised for 5 s"."""
    if isinstance(trigger, EmotesTrigger):
        values = ", ".join(dict.fromkeys(trigger.emotes.values()))
    else:
        values = trigger.value
    return f"{_condition(trigger)} → {values} for {_duration(trigger.lasts_seconds)}"


def describe_rule(rule: Rule) -> str:
    """The whole rule as a sentence, e.g. 'When the mood becomes angry, run "Red lights"'."""
    sentence = f'When the {rule.when.trait} {_change(rule.when)}, run "{rule.do.command.name}"'
    if rule.cooldown_seconds is None:
        return sentence
    return f"{sentence}, at most once every {_duration(rule.cooldown_seconds)}"


def _change(when: TraitChanged) -> str:
    match when.old, when.new:
        case None, None:
            return "changes"
        case None, new:
            return f"becomes {new}"
        case old, None:
            return f"stops being {old}"
        case old, new:
            return f"goes from {old} to {new}"


def _condition(trigger: TriggerSettings) -> str:
    match trigger:
        case EmotesTrigger(emotes=emotes):
            return f"{len(emotes)} emotes" if len(emotes) > 1 else f"Emote {next(iter(emotes))}"
        case RedeemTrigger(reward=reward):
            return f'Redeem "{reward}"'
        case CheerTrigger(minimum_bits=minimum, maximum_bits=maximum):
            return _with_limits("cheer", minimum, maximum, "Bits")
        case RaidTrigger(minimum_viewers=minimum, maximum_viewers=maximum):
            return _with_limits("raid", minimum, maximum, "viewers")
        case DonationTrigger(minimum_amount=minimum, maximum_amount=maximum, currency=currency):
            return _with_limits("donation", minimum, maximum, currency)
        case SubTrigger():
            return "Any sub"
        case FollowTrigger():
            return "Any follow"
        case CustomTrigger(name=name):
            return f'Custom event "{name}"'


def _with_limits(event: str, minimum: float | None, maximum: float | None, unit: str | None) -> str:
    if minimum is not None and maximum is not None:
        amount = f"{_number(minimum)} to {_number(maximum)}"
    elif minimum is not None:
        amount = f"{_number(minimum)}+"
    elif maximum is not None:
        amount = f"up to {_number(maximum)}"
    else:
        return f"Any {event}"
    return f"{event.capitalize()} of {amount} {unit}"


def _amount(amount: Amount) -> str:
    return f"{_number(amount.value)} {amount.unit or '(the currency is missing)'}"


def _duration(seconds: float) -> str:
    if seconds >= 60 and seconds % 60 == 0:
        return f"{_number(seconds / 60)} min"
    return f"{_number(seconds)} s"


def _number(value: float) -> str:
    return f"{value:,.2f}".removesuffix(".00")
