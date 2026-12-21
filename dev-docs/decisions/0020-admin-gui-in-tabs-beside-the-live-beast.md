# 0020. The admin GUI has tabs beside an always visible beast

**Status:** Accepted (2026-12-21).

## Context

The admin GUI will cover watching and testing the beast, its moods and images, its triggers, and its decision mode. It's
built in steps, and the live preview is there to show the effect of each edit. A beast may have dozens of triggers, so
some parts will be long.

## Decision

1. **A side panel always shows the live preview and the current mood**, whatever else is open.
2. **The rest is in tabs next to it:** in the end, Live, Moods, Triggers and Decision mode. The Live tab holds the
   simulate buttons and the recently received events.
3. **A tab is added when its feature is built.** There are no empty tabs.
4. **In a narrow window, the panel moves to the top and shrinks**, since streamers may keep the GUI beside OBS.

Rejected:

* **One long page:** the simplest to build, but the preview scrolls out of view during edits.
* **Separate pages with a menu, and the preview on one of them:** each page gets the full width, but seeing what an edit
  did takes switching pages or a second window.

## Consequences

* The tabs get less than the full width, so long lists such as the triggers must fit beside the panel.
* Switching tabs must not reload the preview.
