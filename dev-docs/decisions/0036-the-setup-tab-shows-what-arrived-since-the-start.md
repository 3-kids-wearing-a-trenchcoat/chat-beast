# 0036. The Setup tab shows what arrived since the start

**Status:** Accepted (2026-12-25).

## Context

Streamers need to see whether an event they connected in Mix It Up works. The beast can't see inside Mix It Up, only that an
event arrives. The test button of Mix It Up's event commands is enough for that.

## Decision

1. **Each event in the Setup tab shows when it last arrived since the beast was started,** or that nothing was received yet.
   Nothing is saved, so a restart clears it.
2. **The ready-made URLs carry a label that says which event they're for,** since the four kinds of subs all arrive as `sub`.
   The label also tells the Twitch and the generic version of an event apart
   ([ADR 0035](0035-twitch-events-by-default-generic-ones-on-request.md)), so the tab can warn when both arrive.
3. **Events simulated in the Live tab don't count,** since they don't come from Mix It Up.

Rejected:

* **Remembering the times after a restart:** it needs a file of its own and tells little more. The display is for checking a
  connection while setting it up, and a connection that breaks later is noticed while the beast runs.
* **Asking Mix It Up which commands exist:** the streamer would have to turn on its Developer API first, and we don't know
  whether it reveals enough.

## Consequences

* After a restart, all events look as if nothing had arrived. The wording must not suggest that they aren't connected.
* An event from a web request made by hand has no label. It still works, but the tab can't tell which kind of sub it was.
