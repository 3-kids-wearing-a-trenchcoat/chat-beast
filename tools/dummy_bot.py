"""Pretends to be a stream bot: sends fake events to a running Chat Beast over HTTP.

    python tools/dummy_bot.py event kind=redeem user=Ann "reward=Make it angry"
    python tools/dummy_bot.py emote-spam --chatters 20 --seconds 30
    python tools/dummy_bot.py redeem-during-chat
    python tools/dummy_bot.py untidy

Like a real bot, it knows nothing about Chat Beast's code (ADR 0008).
"""

import argparse
import io
import json
import random
import sys
import time
from collections.abc import Iterator
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import ProxyHandler, build_opener

type Fields = dict[str, str]
type Step = tuple[float, Fields]
"""Seconds to wait, and then the event to send."""

EMOTES = (
    "PogChamp",
    "SeemsGood",
    "BabyRage",
    "SwiftRage",
    "ResidentSleeper",
    "BibleThump",
    "NotLikeThis",
    "Kappa",
)
REWARDS = ("Make it angry", "Put it to sleep")
OTHER_EVENTS: dict[str, Fields] = {
    "Raid: 250 viewers": {"kind": "raid", "amount": "250", "unit": "viewers"},
    "Raid: 5 viewers": {"kind": "raid", "amount": "5", "unit": "viewers"},
    "Cheer: 500 Bits": {"kind": "cheer", "amount": "500", "unit": "bits"},
    "Donation: 50 USD": {"kind": "donation", "amount": "50", "unit": "USD"},
    "Sub": {"kind": "sub"},
    "Follow": {"kind": "follow"},
    "Custom: dance": {"kind": "custom", "name": "dance"},
}


def chat(chatter: int, *emotes: str) -> Fields:
    return {
        "kind": "chat",
        "platform": "twitch",
        "user_id": str(chatter),
        "user": f"Viewer{chatter}",
        "text": " ".join(("look:", *emotes)),
        "emotes": ",".join(emotes),
    }


def redeem(chatter: int, reward: str) -> Fields:
    return {
        "kind": "redeem",
        "platform": "twitch",
        "user_id": str(chatter),
        "user": f"Viewer{chatter}",
        "reward": reward,
        "amount": "500",
        "unit": "points",
    }


def emote_spam(chatters: int, seconds: float) -> Iterator[Step]:
    """Many chatters post random emotes."""
    count = chatters * 3
    for _ in range(count):
        emotes = random.choices(EMOTES, k=random.randint(1, 4))
        yield seconds / count, chat(random.randint(1, chatters), *emotes)


def redeem_during_chat(chatters: int, seconds: float) -> Iterator[Step]:
    """Chat is happy, and then someone redeems anger."""
    for chatter in range(1, chatters + 1):
        yield seconds / 2 / chatters, chat(chatter, "PogChamp")
    yield 0, redeem(chatters + 1, "Make it angry")
    for chatter in range(1, chatters + 1):
        yield seconds / 2 / chatters, chat(chatter, "SeemsGood")


def untidy(chatters: int, seconds: float) -> Iterator[Step]:
    """The kind of data real bots send when something is odd or missing. Some is invalid."""
    events: list[Fields] = [
        {
            **chat(1),
            "text": 'He said "hi" & left?  100% #1 a=b;c \\ / \n <b>bold</b>',
            "emotes": "",
        },
        {**chat(2, "PogChamp"), "user": "Zoë 🐸 名前"},
        {**chat(3, "PogChamp"), "emotes": " PogChamp , ,BabyRage, "},
        {**chat(4, "PogChamp"), "text": "long " * 2000},
        {"kind": "chat", "text": "no user and no list of emotes BabyRage"},
        {"kind": "redeem", "user": "", "user_id": "", "reward": "", "amount": "", "unit": ""},
        {"kind": "redeem", "user": "$username", "reward": "$rewardname"},
        {"kind": "donation", "user": "Anonymous", "amount": "1,000", "unit": "USD"},
        {"kind": "cheer", "user": "Ann", "amount": "lots", "unit": "bits"},
        {"kind": "Chat", "text": "the kind is wrong"},
        {"text": "the kind is missing"},
        {"kind": "raid", "user": "Bob", "viewers": "250", "rewrad": "a typo"},
    ]
    for event in events:
        yield seconds / len(events), event


SCENARIOS = {
    "emote-spam": emote_spam,
    "redeem-during-chat": redeem_during_chat,
    "untidy": untidy,
}


class Bot:
    def __init__(self, port: int) -> None:
        self._address = f"http://localhost:{port}/event"
        self._opener = build_opener(ProxyHandler({}))  # Never through a proxy.

    def send(self, fields: Fields) -> tuple[bool, str]:
        """Send an event. Returns whether it was accepted, and a line describing the reply."""
        url = f"{self._address}?{urlencode(fields, quote_via=quote)}"
        try:
            with self._opener.open(url, timeout=10) as response:
                reply = json.load(response)
        except HTTPError as error:
            reply = json.load(error)
        shown = " ".join(f"{field}={value[:40]!r}" for field, value in fields.items())
        reason = f" ({reply['reason']})" if "reason" in reply else ""
        return reply["status"] == "accepted", f"{reply['status']}: {shown}{reason}"


def unreachable(error: URLError) -> str:
    return f"Chat Beast can't be reached: {error.reason}"


def field(text: str) -> tuple[str, str]:
    name, separator, value = text.partition("=")
    if not (name and separator):
        raise argparse.ArgumentTypeError(f"{text!r} isn't of the form name=value")
    return name, value


def main() -> int:
    parser = argparse.ArgumentParser(description="Sends fake events to a running Chat Beast.")
    parser.add_argument("--port", type=int, default=8420, help="default: %(default)s")
    commands = parser.add_subparsers(dest="command", required=True)
    event = commands.add_parser("event", help="Send one event.")
    event.add_argument("fields", nargs="+", type=field, metavar="name=value")
    for name, scenario in SCENARIOS.items():
        command = commands.add_parser(name, help=scenario.__doc__)
        command.add_argument("--chatters", type=int, default=20, help="default: %(default)s")
        command.add_argument("--seconds", type=float, default=10, help="default: %(default)s")
    options = parser.parse_args()

    if isinstance(sys.stdout, io.TextIOWrapper):
        # Escape what the output's encoding lacks, such as emoji on Windows, instead of failing.
        sys.stdout.reconfigure(errors="backslashreplace")

    bot = Bot(options.port)
    try:
        if options.command == "event":
            accepted, reply = bot.send(dict(options.fields))
            print(reply)
            return 0 if accepted else 1
        for wait, fields in SCENARIOS[options.command](options.chatters, options.seconds):
            time.sleep(wait)
            print(bot.send(fields)[1])
    except URLError as error:
        print(unreachable(error), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
