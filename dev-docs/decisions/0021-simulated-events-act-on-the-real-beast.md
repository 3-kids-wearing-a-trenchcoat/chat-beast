# 0021. Simulated events act on the real beast

**Status:** Accepted (2026-12-21).

## Context

The admin GUI has buttons that simulate events, so that a beast can be tested without a stream or a bot. They could act
on the beast that viewers see, or on a private copy. Testing mostly happens before a stream, when the streamer wants to
check the whole setup, including OBS.

## Decision

1. **A simulated event takes the same path as one from a bot**, so its effect shows in the preview and in OBS.
2. **A label by the buttons says that test events also show on stream**, and the recently received events mark them as
   tests.
3. **A "Back to default" button clears all live requests and overrides**, chat's included, so every trait returns to its
   default at once. Decision modes start fresh, as when a trait's mode is switched
   ([ADR 0010](0010-decision-modes-keep-their-own-state.md)).

Rejected:

* **A separate test beast:** safe to use during a stream, but it can't test OBS, and the GUI would have to show two
  beasts or switch between them.
* **A switch between the two:** covers both uses, but both have to be built, and it's easy to forget how it's set.

## Consequences

* Testing during a stream changes what viewers see, and simulated votes count alongside chat's.
* A connected bot also reacts to mood changes caused by a test.
* The streamer can use "Back to default" live, when the beast is in a mood they don't want.
* Trying out edits privately before they go live may still need a test beast. That's considered when deciding how edits
  reach the running beast.
