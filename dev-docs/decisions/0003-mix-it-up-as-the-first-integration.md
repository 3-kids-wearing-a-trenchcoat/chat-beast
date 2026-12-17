# 0003. Mix It Up as the first integration

**Status:** Accepted (2026-12-17).

## Context

Real feedback can come soonest from streamers who use Mix It Up. Streamer.bot has the more capable integration
interface (a WebSocket server that outside programs can subscribe to), but starting with it would delay that feedback.

Mix It Up's [Developer API](https://mixitup.bot/docs/reference/developer-api) is request/response only: it can run
commands, send chat and read users, but it doesn't push events out. Its
[Web Request action](https://mixitup.bot/docs/actions/web-request-action) can call any URL, with special
identifiers such as `$message` filled in. It URL-encodes them in the URL but inserts them unescaped into a
request body. Its [webhooks](https://mixitup.bot/docs/webhooks) are incoming, and it isn't documented whether a
local program could use them.

## Decision

1. **Mix It Up is the first bot integration.**
2. **Inbound, it's a template plugin:** the streamer adds a Web Request action to each relevant Mix It Up event
   command, sending a standard event to the beast's local intake.
3. **Event details go in the URL query string, never in a request body**, since only URL values are escaped.
4. **The recommended setup forwards events and maps them in the beast:** about six generic forwarding actions,
   set up once.
5. **Outbound, the beast runs a command through the Developer API** (`POST /commands/{id}`) that the streamer
   picks, passing beast event details (e.g. `oldmood`, `newmood`) as special identifiers.

Rejected:

* **Streamer.bot first:** the better interface, but feedback would come later. It's planned next.
* **Mix It Up webhooks:** it's unclear whether a local program can receive them.

Details are in [Mix It Up integration](../mix-it-up-integration.md).

## Consequences

* The beast must answer the Web Request quickly (it times out after 10 seconds), and process afterwards.
* The streamer must set up the forwarding actions and enable the Developer API, so the beast should show the URLs
  to paste and the events it has received.
* Mix It Up is Windows-only, so end-to-end tests need a Windows VM or a Windows machine.
* Some details still need verifying, such as the user id identifier's name and whether localhost targets work
  (see [Open questions](../roadmap.md#open-questions)).
