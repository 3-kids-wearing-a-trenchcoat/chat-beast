# 0033. A Setup tab for OBS and the stream bot

**Status:** Accepted (2026-12-25).

## Context

A streamer has to connect Chat Beast to two other programs: OBS shows the overlay, and the stream bot sends the events. The
overlay's address is only shown in the program's console window, and the bot's web requests are made by hand. The admin GUI
has tabs beside the live beast ([ADR 0020](0020-admin-gui-in-tabs-beside-the-live-beast.md)), and none of them is about
setup.

## Decision

1. **The admin GUI gets a "Setup" tab,** with one part for adding the beast to OBS and one for connecting Mix It Up.
2. **It's the last tab,** since it's mostly needed once. The Live tab still opens first.
3. **Other bots get their own part in this tab** when they're supported.

Rejected:

* **A tab only for Mix It Up:** smaller, but the overlay's address would still have no place, and each new bot would need
  another tab.
* **A section in the Live tab:** events would arrive right where they're set up, but the Live tab is used during streams,
  and setup steps would clutter it.

## Consequences

* The whole first-time setup is in one place.
* There's a sixth tab, which is rarely needed after the setup.
