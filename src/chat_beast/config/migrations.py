"""Upgrades for config files from older versions."""

from collections.abc import Callable, Mapping
from typing import Any

CURRENT_VERSION = 1

type Migration = Callable[[dict[str, Any]], dict[str, Any]]

MIGRATIONS: Mapping[int, Migration] = {}
"""For each old version, the function that turns its data into the next version's.

When the format changes, raise `CURRENT_VERSION` and add the function for the version before it.
"""


def upgrade(
    data: dict[str, Any],
    migrations: Mapping[int, Migration] = MIGRATIONS,
    target: int = CURRENT_VERSION,
) -> dict[str, Any]:
    """Upgrade the data one version at a time."""
    for version in range(data["version"], target):
        data = {**migrations[version](data), "version": version + 1}
    return data
