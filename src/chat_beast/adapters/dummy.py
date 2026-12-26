"""Stands in for a real bot: logs what the beast tells it."""

import logging

from chat_beast.core.traits import TraitChange

logger = logging.getLogger(__name__)


class DummyAdapter:
    async def send(self, change: TraitChange) -> None:
        logger.info("%s changed: %s -> %s", change.trait, change.old, change.new)
