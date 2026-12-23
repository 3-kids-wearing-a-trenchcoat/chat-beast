# 0023. Each item is saved on its own, and applies at once

**Status:** Accepted (2026-12-21). Amended by [ADR 0027](0027-triggers-are-edited-in-one-ranked-list.md): deleting a
trigger ends its live override.

## Context

The admin GUI is going to edit the beast's config. The beast may be live on stream at the time, and the preview beside
the tabs shows the running beast ([ADR 0020](0020-admin-gui-in-tabs-beside-the-live-beast.md)). So it matters when an
edit reaches the running beast, and what happens then to the requests chat has already made.

## Decision

1. **The streamer edits one item at a time**, such as a mood or a trigger, in a form with **Save** and **Cancel**.
2. **Saving checks the edit, writes the config file and changes the running beast right away.** If something is wrong,
   the form stays open and says why, and nothing changes.
3. **Dragging needs no Save**: moving the beast or reordering triggers applies on release.
4. **Saving doesn't reset the beast.** Live requests and overrides stay, except those for a value that no longer exists.
   Switching a trait's decision mode still starts fresh ([ADR 0010](0010-decision-modes-keep-their-own-state.md)).
5. **Undo takes back the last change**, and applies at once like any other change.

Rejected:

* **Applying every change as it's made:** half-finished edits, such as a mood without an image, could show on stream.
* **One Save button for everything:** related changes go live together, but the preview can't show an edit before it's
  saved, and unsaved work is easy to lose or forget.
* **Restarting the beast on every save:** simpler to build, but the mood would visibly jump on stream, and viewers could
  lose requests they spent channel points on.

## Consequences

* Changes to several items go live one by one.
* The running beast must be able to take on new settings. Overrides are ranked by their trigger's position
  ([ADR 0017](0017-triggers-are-ranked-by-their-order.md)), so they must follow their trigger when the list is reordered.
* Images that are replaced or deleted must be kept for as long as Undo can bring them back.
* Edits made to the file by hand while the beast is running are lost at the next save.
