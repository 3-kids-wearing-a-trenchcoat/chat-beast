# 0015. Images are chosen by layers with rules

**Status:** Accepted (2026-12-19).

## Context

The beast's state is divided into traits that change independently: a "sit" command can change the pose while the mood
stays happy, and when happy times out, the beast stays seated with a neutral face. Something has to turn the traits'
values into a picture.

Streamers should be free to work in different ways: one explicit image for every combination, base images with
expressions and accessories on top, or a mix with exceptions, such as a different neutral face when seated. When the body
moves, the same faces should be reusable at the new position.

## Decision

1. **The beast is a stack of layers.** Each layer has a list of rules: "when these traits have these values, show this
   image". For example:

   | Layer | When | Show |
   |---|---|---|
   | Body | *(otherwise)* | `standing.png` |
   | Body | sitting | `sitting.png` |
   | Face | *(otherwise)* | `neutral.png` |
   | Face | happy | `happy.png` |
   | Face | neutral + sitting | `neutral-sitting.png` |
   | Hat | hat is on | `hat.png` |

2. **The most specific matching rule wins**, i.e. the one with the most conditions. If two are equally specific, the
   higher one in the list wins.
3. **If no rule matches, the layer shows nothing.** This is how accessories turn off.
4. **Any layer can react to any trait, and any trigger can change any trait.** Nothing ties a kind of trigger to a kind
   of change.
5. **Layers are optional.** One layer with a rule for each combination gives full manual control.
6. **Images can have named attachment points**, such as "head", and other layers can attach to them. The position is set
   once per body image, and everything attached to it follows.
7. **The first version supports one layer with rules on the mood**, saved in this format from the start.

Rejected:

* **One image per combination as the only way:** simple and fully controlled, but the number of images explodes.
* **One layer per trait:** few images, but no exceptions.
* **An offset set separately on each layer for each pose:** it has to be repeated for the face, the hat and every
  accessory added later.

## Consequences

* Adding layers, poses and attachment points later doesn't break existing setups.
* A combination can be left without an image by mistake. The admin GUI can show a grid of all combinations, so gaps are
  easy to spot.
* Choosing images only depends on the traits' values, so it's part of the core and easy to test. The overlay just draws
  the layers it's sent.
