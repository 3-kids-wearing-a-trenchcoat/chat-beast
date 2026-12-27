"""Groups of triggers, each with a decision mode of its own (ADR 0054)."""

from collections.abc import Mapping, Sequence

from pydantic import Field

from chat_beast.core.events import StandardEvent
from chat_beast.core.meter import Bar, Meter
from chat_beast.core.modes import ModeSettings, VoteSettings
from chat_beast.core.requests import Request
from chat_beast.core.settings import Settings
from chat_beast.core.triggers import TriggerSettings


class GroupSettings(Settings):
    name: str = Field(min_length=1)
    mode: ModeSettings
    """How the group decides between the requests of its triggers."""
    triggers: tuple[TriggerSettings, ...] = ()

    def requests(self, event: StandardEvent) -> list[Request]:
        """What its triggers ask for when this event arrives, in their order."""
        requests = (trigger.match(event) for trigger in self.triggers)
        return [request for request in requests if request is not None]


class LiveGroup:
    """A group's decision mode, and whether its vote brings up the meter."""

    def __init__(self, settings: GroupSettings) -> None:
        self.settings = settings
        self._mode = settings.mode.create()
        self._meter = Meter()
        self._update_meter()

    @property
    def value(self) -> str | None:
        """What the group wants to show, or None if nothing is active."""
        return self._mode.value()

    @property
    def has_meter(self) -> bool:
        """Whether its vote can bring up the meter, now or later."""
        mode = self.settings.mode
        return isinstance(mode, VoteSettings) and mode.meter.show != "never"

    def request(self, requests: Sequence[Request], now: float) -> None:
        self._mode.request(requests, now)
        self._update_meter()

    def tick(self, now: float) -> None:
        self._mode.tick(now)
        self._update_meter()

    def change(self, settings: GroupSettings, new_names: Mapping[str, str]) -> None:
        """Take on edited settings. Only another decision mode drops the requests."""
        if settings.mode.type == self.settings.mode.type:
            self._mode.change_values(new_names)
            self._mode.change_settings(settings.mode)
        else:
            self._mode = settings.mode.create()
        self.settings = settings
        self._update_meter()

    def bars(self, current: str) -> tuple[Bar, ...] | None:
        """What the vote meter shows of this group, or None if it doesn't bring it up."""
        tally = self._mode.display()
        return None if tally is None else self._meter.bars(tally, current)

    def _update_meter(self) -> None:
        if isinstance(self.settings.mode, VoteSettings):
            self._meter.update(self.settings.mode.meter, self._mode.display())
