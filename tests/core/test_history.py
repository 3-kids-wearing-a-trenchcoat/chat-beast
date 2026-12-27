from datetime import datetime

from chat_beast.core.beast import Fired
from chat_beast.core.events import StandardEvent
from chat_beast.core.history import History
from chat_beast.core.requests import Request

NOW = datetime(2026, 12, 21, 20, 0)
CHAT = StandardEvent(kind="chat", text="hello")
FIRED = (Fired("mood", "Thanks", Request("happy", 5)),)


def numbers(history: History, idle_chat: bool) -> list[int]:
    return [event.number for event in history.newest(idle_chat)]


def test_chat_that_fires_nothing_does_not_push_out_the_rest() -> None:
    history = History(size=3)
    history.accept(StandardEvent(kind="raid"), (), False, NOW)
    history.reject("user=Ann", "kind is missing", NOW)
    history.accept(CHAT, FIRED, False, NOW)
    for _ in range(10):
        history.accept(CHAT, (), False, NOW)
    assert numbers(history, idle_chat=False) == [3, 2, 1]
    assert numbers(history, idle_chat=True) == [13, 12, 11]
    assert history.count == 13


def test_only_the_newest_events_are_kept() -> None:
    history = History(size=2)
    for _ in range(5):
        history.accept(StandardEvent(kind="raid"), (), False, NOW)
    assert numbers(history, idle_chat=False) == [5, 4]
