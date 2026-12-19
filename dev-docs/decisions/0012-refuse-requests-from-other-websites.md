# 0012. Local endpoints refuse requests from other websites

**Status:** Accepted (2026-12-19).

## Context

The beast listens on localhost only and doesn't authenticate callers. That keeps other computers out, but not websites:
any page open in the streamer's browser can make that browser send requests to localhost. Events arrive as GET requests
([ADR 0011](0011-events-arrive-as-get-requests.md)), which are especially easy to trigger this way.

Fake events are low stakes: the worst case is a prank mood change. The admin GUI matters more, since a website that
reached it might change the config or upload an image that then appears live on stream.

## Decision

1. **The beast listens on localhost only.**
2. **Every endpoint refuses requests that a browser marks as coming from another site**, using the `Sec-Fetch-Site` and
   `Origin` headers. Requests without these headers are let through, since bots aren't browsers.
3. **Every endpoint refuses requests addressed to any name other than localhost**, using the `Host` header. This blocks
   DNS rebinding, where a website points its own domain at the streamer's computer.
4. **WebSockets get the same checks**, since browsers don't restrict them by default.
5. **No GET request changes anything in the admin GUI.** Events are the only exception.

Rejected:

* **Listening on localhost only, without further checks:** nothing to build, but it leaves the events and the admin GUI
  open to websites.
* **A secret key in event URLs:** the strongest, but out of proportion to the risk. URLs get longer, the key can leak on
  stream, and changing it means updating every bot action. It can be added later as an optional setting.

## Consequences

* The streamer has nothing to set up, and opening an event URL in a browser still works for testing.
* Other programs on the same computer can still send events. A program already running there could do far worse.
* A bot that sends browser headers of its own could be refused. Mix It Up isn't expected to, but this is checked when
  testing with it.
