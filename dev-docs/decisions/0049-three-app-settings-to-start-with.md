# 0049. Three app settings to start with

**Status:** Accepted (2026-12-26).

## Context

The port gets a settings file ([ADR 0048](0048-streamers-can-change-the-port.md)), which makes other settings cheap to add. Each
one is also something that streamers have to understand.

The Setup tab's switch for streaming on platforms other than Twitch
([ADR 0035](0035-twitch-events-by-default-generic-ones-on-request.md)) isn't saved. After a restart, it's off until a generic event
arrives. Until then, the tab offers the wrong files, and connecting those makes some events count twice.

## Decision

The app settings are:

1. **The port** ([ADR 0048](0048-streamers-can-change-the-port.md)).
2. **Whether the streamer is also on platforms other than Twitch.** The switch stays where it is, and is now remembered.
3. **Whether starting Chat Beast opens the admin GUI,** on by default. When it's off, the tray icon still opens it, and so does
   starting Chat Beast again while it's running.

The port and the third setting are in the "Chat Beast" section of the Setup tab.

Rejected:

* **Starting with Windows, for now:** handy, but Chat Beast would also run when the streamer isn't streaming. It can be added
  later.
* **Mix It Up's address:** Mix It Up normally uses the same one on every computer. It can be added when someone needs it.

## Consequences

* Once everything is set up, starting Chat Beast doesn't have to add a browser tab before every stream.
* With the third setting off, only the tray icon shows that Chat Beast has started.
