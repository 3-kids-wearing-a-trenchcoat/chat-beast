import asyncio
import logging

import pytest

from chat_beast.adapters.dummy import DummyAdapter
from chat_beast.core.traits import TraitChange


def test_changes_are_logged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO):
        asyncio.run(DummyAdapter().send(TraitChange("mood", "neutral", "angry")))
    assert caplog.messages == ["mood changed: neutral -> angry"]
