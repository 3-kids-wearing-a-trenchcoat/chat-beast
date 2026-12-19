from chat_beast.core.layers import ImageRule, Layer

FACE = Layer(
    name="face",
    images=(
        ImageRule(show="neutral.png"),
        ImageRule(show="happy.png", when={"mood": "happy"}),
        ImageRule(show="sitting.png", when={"pose": "sitting"}),
        ImageRule(show="neutral-sitting.png", when={"mood": "neutral", "pose": "sitting"}),
    ),
)


def test_the_most_specific_rule_wins() -> None:
    assert FACE.image({"mood": "neutral", "pose": "standing"}) == "neutral.png"
    assert FACE.image({"mood": "happy", "pose": "standing"}) == "happy.png"
    assert FACE.image({"mood": "neutral", "pose": "sitting"}) == "neutral-sitting.png"


def test_the_first_of_equally_specific_rules_wins() -> None:
    assert FACE.image({"mood": "happy", "pose": "sitting"}) == "happy.png"


def test_a_layer_without_a_match_shows_nothing() -> None:
    hat = Layer(name="hat", images=(ImageRule(show="hat.png", when={"hat": "on"}),))
    assert hat.image({"hat": "off"}) is None
