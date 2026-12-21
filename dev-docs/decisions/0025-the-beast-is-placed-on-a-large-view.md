# 0025. The beast is placed on a large view of the screen

**Status:** Accepted (2026-12-21).

## Context

The beast has a size and a position on a page that covers the whole stream
([ADR 0022](0022-the-overlay-covers-the-whole-stream.md)), so the admin GUI must let the streamer choose them. The preview
in the side panel is only 320 pixels wide, where one pixel is six on a full HD stream.

## Decision

1. **A Position tab shows a large view of the whole screen**, on which the streamer drags the beast.
2. **A slider sets its size**, and buttons move it to a corner, an edge or the center.
3. **The change applies on release** ([ADR 0023](0023-each-item-is-saved-on-its-own.md)). While dragging, only this view
   moves, not the beast on stream. Undo takes back the last one.

Rejected:

* **Dragging in the side panel's preview:** no extra tab, but it's imprecise, and easy to do by accident while live.
* **Only sliders and buttons:** the simplest to build, but clumsy for anything other than a corner.

## Consequences

* Waypoints can later be set on the same view.
* The buttons and the slider also make placing the beast possible with the keyboard.
