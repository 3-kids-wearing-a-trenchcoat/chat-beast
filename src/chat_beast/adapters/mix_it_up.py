"""Mix It Up (dev-docs/mix-it-up-integration.md): the web requests it needs, as files to import."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from chat_beast.core.events import EventKind

LABEL = "label"
"""The query field that says which ready-made URL an event came from (ADR 0036)."""
UNFILLED = re.compile(r"\$[A-Za-z][A-Za-z0-9]*")
WHO = "platform=$streamingplatform&user_id=$userid&user=$username"


@dataclass(frozen=True)
class EventCommand:
    """One of Mix It Up's event commands, and what it sends to the beast."""

    label: str
    title: str
    group: str
    """Where it is in Mix It Up's list of events."""
    command: str
    """What Mix It Up calls it."""
    number: int
    """Mix It Up's own number for this event."""
    kind: EventKind
    values: str
    """What the URL has besides the kind and the user, with Mix It Up's identifiers."""

    @property
    def query(self) -> str:
        values = f"&{self.values}" if self.values else ""
        return f"kind={self.kind}&{WHO}{values}&{LABEL}={self.label}"

    @property
    def file_name(self) -> str:
        return f"Chat Beast - {self.command}.miucommand"


# These have only one version.
CHAT = EventCommand(
    "chat",
    "Chat messages",
    "Chat",
    "Chat Message Received",
    53,
    "chat",
    "text=$message&emotes=$messageemotes",
)
REDEEM = EventCommand(
    "redeem",
    "Channel point redeems",
    "Twitch",
    "Twitch Channel Points Redeemed",
    271,
    "redeem",
    "reward=$rewardname&text=$message&amount=$rewardcost&unit=points",
)
CHEER = EventCommand(
    "cheer",
    "Cheers",
    "Twitch",
    "Twitch Channel Bits Cheered",
    270,
    "cheer",
    "text=$message&amount=$bitsamount&unit=bits",
)
DONATION = EventCommand(
    "donation",
    "Donations",
    "Generic",
    "Generic Donation",
    1999,
    "donation",
    "text=$donationmessage&amount=$donationamountnumber&unit=$donationcurrency",
)


def _event_commands(generic: bool) -> tuple[EventCommand, ...]:
    """All events, with Mix It Up's generic version of those that have one, or Twitch's."""
    group, prefix = ("Generic", "") if generic else ("Twitch", "Twitch ")

    def version(
        label: str,
        title: str,
        command: str,
        numbers: tuple[int, int],
        kind: EventKind,
        values: str = "",
    ) -> EventCommand:
        """The numbers are Twitch's and the generic one."""
        return EventCommand(
            f"{group.lower()}-{label}",
            title,
            group,
            f"{prefix}Channel {command}",
            numbers[generic],
            kind,
            values,
        )

    return (
        CHAT,
        REDEEM,
        CHEER,
        version(
            "raid", "Raids", "Raided", (203, 4), "raid", "amount=$raidviewercount&unit=viewers"
        ),
        version("follow", "Follows", "Followed", (210, 10), "follow"),
        version("sub", "New subs", "Subscribed", (220, 20), "sub", "text=$message"),
        version("resub", "Renewed subs", "Resubscribed", (221, 21), "sub", "text=$message"),
        version("gift", "Gifted subs", "Subscription Gifted", (222, 22), "sub"),
        version(
            "mass-gift",
            "Mass gifted subs",
            "Mass Subscriptions Gifted",
            (223, 23),
            "sub",
            "amount=$subsgiftedamount&unit=subs",
        ),
        DONATION,
    )


TWITCH = _event_commands(generic=False)
GENERIC = _event_commands(generic=True)
LABELS = {command.label for command in (*TWITCH, *GENERIC)}


class MixItUp:
    """Hands out what a streamer imports into Mix It Up, and sees what arrives from it."""

    def __init__(self, address: str) -> None:
        self._address = address
        """The beast's own, such as http://localhost:8420."""
        self.last_received: dict[str, datetime] = {}
        """When an event with each label last arrived since the start."""

    def receive(self, query: Mapping[str, str]) -> dict[str, str]:
        """An arriving event's query without what's special about Mix It Up.

        Events don't say which bot sent them, so this must be harmless for those of other bots.
        """
        # Mix It Up leaves the name of an identifier that has no value (ADR 0032).
        given = {
            field: value for field, value in query.items() if not UNFILLED.fullmatch(value.strip())
        }
        if given.get(LABEL) in LABELS:
            self.last_received[given.pop(LABEL)] = datetime.now()
        if "platform" in given:
            # It says "Twitch", but other URLs may say "twitch", for the same chatters.
            given["platform"] = given["platform"].lower()
        return given

    def commands(self, generic: bool) -> tuple[EventCommand, ...]:
        """The events to connect, with the generic version of those that have one, or Twitch's."""
        return GENERIC if generic else TWITCH

    def in_both_versions(self) -> set[str]:
        """The labels of events that arrived in the Twitch and in the generic version, so that they
        may count twice."""
        return {
            label
            for twitch, generic in zip(TWITCH, GENERIC, strict=True)
            if twitch != generic and {twitch.label, generic.label} <= self.last_received.keys()
            for label in (twitch.label, generic.label)
        }

    def url(self, command: EventCommand) -> str:
        return f"{self._address}/event?{command.query}"

    def file(self, command: EventCommand) -> bytes:
        """The file to import. Importing only copies the action into the command that's open."""
        action = {
            "$type": "MixItUp.Base.Model.Actions.WebRequestActionModel, MixItUp.Base",
            "ID": "ad6cf6a4-3b2a-477f-a6a4-a72063fc5d92",
            "Name": "Chat Beast",
            "Type": 11,
            "Enabled": True,
            "Url": self.url(command),
            "ResponseType": 0,
            "JSONToSpecialIdentifiers": None,
            "HttpMethod": 0,
            "CustomHeaders": {
                "$type": "System.Collections.Generic.Dictionary`2[[System.String, "
                "System.Private.CoreLib],[System.String, System.Private.CoreLib]], "
                "System.Private.CoreLib"
            },
            "RequestBody": None,
        }
        content = {
            "$type": "MixItUp.Base.Model.Commands.EventCommandModel, MixItUp.Base",
            "EventType": command.number,
            "ID": "8ec23d30-f314-4b94-bc62-49c5b467e864",
            "Name": command.command,
            "Type": 2,
            "IsEnabled": True,
            "Unlocked": False,
            "IsEmbedded": False,
            "GroupName": None,
            "Triggers": [],
            "Requirements": {
                "$type": "MixItUp.Base.Model.Requirements.RequirementsSetModel, MixItUp.Base",
                "Requirements": [],
            },
            "Actions": [action],
        }
        return json.dumps(content, indent=2).encode()
