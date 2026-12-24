"""When the vote meter shows, and what (ADR 0029)."""

from typing import Any

import pytest

from chat_beast.core.beast import Beast, BeastSettings
from chat_beast.core.editing import change_mode, make_trigger, place_meter
from chat_beast.core.events import StandardEvent, User
from chat_beast.core.meter import MAX_BARS, Bar, MeterSettings
from chat_beast.core.modes import InstantSettings

VALUES = ["neutral", "happy", "angry", "sad", "shy", "silly", "calm"]


def settings(mode: str = "vote", **meter: Any) -> BeastSettings:
    def custom(name: str, value: str, **fields: Any) -> dict[str, Any]:
        base = {"type": "custom", "trait": "mood", "lasts_seconds": 60, "priority": "low"}
        return {**base, "name": name, "value": value, **fields}

    return BeastSettings.model_validate(
        {
            "traits": {
                "mood": {
                    "values": VALUES,
                    "default": "neutral",
                    "mode": {"type": mode, "minimum_seconds": 0},
                    "meter": meter,
                }
            },
            "layers": [{"name": "beast", "images": [{"show": "neutral.png"}]}],
            "triggers": [
                *(custom(value, value) for value in VALUES),
                custom("quiet", "angry", brings_up_meter=False),
                custom("important", "sad", priority="high", brings_up_meter=False),
                {
                    "type": "raid",
                    "trait": "mood",
                    "value": "happy",
                    "action": "override",
                    "lasts_seconds": 60,
                },
            ],
        }
    )


def vote(beast: Beast, name: str, user: str = "ann", now: float = 0) -> None:
    beast.handle(StandardEvent(kind="custom", name=name, user=User(id=user)), now)


def bars(beast: Beast) -> tuple[Bar, ...] | None:
    [meter] = beast.meters()
    return meter.bars


def test_it_shows_while_there_are_votes() -> None:
    beast = Beast(settings())
    assert bars(beast) is None
    vote(beast, "happy")
    assert bars(beast) == (Bar("happy", 1, current=True),)
    beast.tick(60)
    assert bars(beast) is None


def test_a_chatters_new_vote_replaces_the_old_one() -> None:
    beast = Beast(settings())
    vote(beast, "happy")
    vote(beast, "angry")
    assert bars(beast) == (Bar("angry", 1, current=True),)


def test_it_needs_the_minimum_to_appear_but_not_to_stay() -> None:
    beast = Beast(settings(minimum_votes=2))
    vote(beast, "happy", "ann", now=0)
    assert bars(beast) is None
    vote(beast, "happy", "bob", now=30)
    assert bars(beast) == (Bar("happy", 2, current=True),)
    beast.tick(60)
    assert bars(beast) == (Bar("happy", 1, current=True),)
    beast.tick(90)
    assert bars(beast) is None
    vote(beast, "happy", "ann", now=91)
    assert bars(beast) is None


def test_a_trigger_can_leave_it_hidden_but_its_votes_show_once_it_is_up() -> None:
    beast = Beast(settings())
    vote(beast, "quiet", "ann", now=0)
    vote(beast, "quiet", "bob", now=20)
    assert bars(beast) is None
    vote(beast, "happy", "cat", now=0.5)
    assert bars(beast) == (Bar("angry", 2, current=True), Bar("happy", 1, current=False))
    beast.tick(61)  # Bob's vote is still live, but it doesn't bring up the meter.
    assert bars(beast) is None


def test_votes_that_do_not_count_now_do_not_bring_it_up() -> None:
    beast = Beast(settings())
    vote(beast, "happy")
    vote(beast, "important", now=1)
    assert bars(beast) is None


@pytest.mark.parametrize("show", ["never", "always"])
def test_it_can_be_off_or_always_there(show: str) -> None:
    beast = Beast(settings(show=show))
    assert [meter.bars for meter in beast.meters()] == ([] if show == "never" else [()])
    vote(beast, "happy")
    assert len(beast.meters()) == (0 if show == "never" else 1)


def test_the_instant_mode_has_none() -> None:
    beast = Beast(settings("instant", show="always"))
    vote(beast, "happy")
    assert beast.meters() == []


def test_only_the_values_with_the_most_votes_fit() -> None:
    beast = Beast(settings())
    for number, value in enumerate(VALUES):
        for user in range(number + 1):
            vote(beast, value, f"{value}{user}")
    shown = bars(beast)
    assert shown is not None
    assert [bar.value for bar in shown] == ["calm", "silly", "shy", "sad", "angry"]
    assert len(shown) == MAX_BARS


def test_the_current_value_is_not_always_the_first() -> None:
    beast = Beast(settings())
    for number in range(20):
        vote(beast, "happy", f"a{number}")
    for number in range(21):
        vote(beast, "angry", f"b{number}")
    assert bars(beast) == (Bar("angry", 21, current=False), Bar("happy", 20, current=True))


def test_it_stays_up_during_an_override_and_marks_what_shows() -> None:
    beast = Beast(settings())
    vote(beast, "angry")
    beast.handle(StandardEvent(kind="raid"), 1)
    assert beast.values == {"mood": "happy"}
    assert bars(beast) == (Bar("angry", 1, current=False),)


def test_back_to_default_hides_it() -> None:
    beast = Beast(settings())
    vote(beast, "happy")
    beast.reset()
    assert bars(beast) is None


def test_changing_and_moving_it_keeps_the_votes() -> None:
    before = settings(show="never")
    beast = Beast(before)
    vote(beast, "happy")
    trait = before.traits["mood"]
    edit = change_mode(before, "mood", trait.mode, MeterSettings())
    assert edit.description == "Changed when the vote meter shows"
    beast.change(edit.settings, edit.renamed, edit.moved, 1)
    assert bars(beast) == (Bar("happy", 1, current=True),)
    edit = place_meter(edit.settings, "mood", {"x_percent": 50})
    beast.change(edit.settings, edit.renamed, edit.moved, 2)
    [meter] = beast.meters()
    assert (meter.placement.x_percent, meter.placement.y_percent) == (50, 100)
    assert meter.bars == (Bar("happy", 1, current=True),)


def test_it_keeps_its_settings_in_another_mode() -> None:
    before = settings(minimum_votes=7)
    instant = InstantSettings(type="instant")
    edit = change_mode(before, "mood", instant, before.traits["mood"].meter)
    assert edit.settings.traits["mood"].meter.minimum_votes == 7


def test_an_override_cannot_bring_it_up() -> None:
    override = {"type": "sub", "trait": "mood", "value": "happy", "lasts_seconds": 5}
    with pytest.raises(Exception, match="isn't a vote"):
        make_trigger({**override, "action": "override", "brings_up_meter": True})
