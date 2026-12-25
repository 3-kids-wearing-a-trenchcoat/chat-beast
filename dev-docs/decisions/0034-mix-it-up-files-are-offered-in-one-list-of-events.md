# 0034. Mix It Up files are offered in one list of events

**Status:** Accepted (2026-12-25).

## Context

The Setup tab ([ADR 0033](0033-a-setup-tab-for-obs-and-the-stream-bot.md)) offers ready-made files for Mix It Up. There are
ten events to connect: chat messages, redeems, cheers, raids, follows, donations, and new, renewed, gifted and mass gifted
subs. Mix It Up imports a file into one open command at a time, so connecting all ten is tedious, and most streamers only
use some of them.

## Decision

1. **The Setup tab lists all events, each with its own download.**
2. **The events the beast's triggers use come first,** in a group of their own that says so. The rest follow under "Other
   events".
3. **Each event also has a "Copy URL" button,** for streamers who add the web request themselves or already have a command
   on that event.

Rejected:

* **Only the events the triggers use:** the shortest list, but events would seem to be missing, and none could be connected
  in advance.
* **One ZIP file with all of them:** a single download, but it has to be unpacked, each file still has to be imported
  separately, and nothing shows which ones matter.

## Consequences

* A streamer who only uses emotes and redeems has two events to connect, not ten.
* A sub trigger fires for all four kinds of subs, so it puts four events in the first group.
* A trigger for a new kind of event means coming back to the Setup tab. Whether the Triggers tab points that out isn't
  decided.
