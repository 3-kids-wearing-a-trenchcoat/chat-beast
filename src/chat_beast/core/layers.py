"""Layers: how the traits' values become a picture (ADR 0015)."""

from collections.abc import Mapping

from pydantic import Field

from chat_beast.core.settings import Settings


class ImageRule(Settings):
    """Shows an image when the traits have the given values. Without any, it always matches."""

    show: str = Field(pattern=r"^[^/\\]+$")
    """The name of a file in the beast's images folder."""
    when: dict[str, str] = Field(default_factory=dict)
    """Trait names and the values they must have."""

    def matches(self, values: Mapping[str, str]) -> bool:
        return all(values.get(trait) == value for trait, value in self.when.items())


class Layer(Settings):
    name: str
    images: tuple[ImageRule, ...] = Field(min_length=1)

    def image(self, values: Mapping[str, str]) -> str | None:
        """The image of the most specific matching rule; of equals, the first one listed."""
        matching = [rule for rule in self.images if rule.matches(values)]
        best = max(matching, key=lambda rule: len(rule.when), default=None)
        return best.show if best else None
