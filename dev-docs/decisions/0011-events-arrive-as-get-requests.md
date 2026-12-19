# 0011. Events arrive as GET requests with everything in the URL

**Status:** Accepted (2026-12-19).

## Context

Bots deliver [standard events](../standard-events.md) to the beast's local intake
([ADR 0002](0002-source-agnostic-core-fed-by-standard-events.md)). Mix It Up comes first, and it escapes values in a
URL but not in a request body ([ADR 0003](0003-mix-it-up-as-the-first-integration.md)), so a JSON body would break on a
quote in a chat message. Its [Web Request action](https://mixitup.bot/docs/actions/web-request-action) supports both
GET and POST.

The draft event format also had a gap: `custom` events carry a name chosen by the streamer, but there was no field for
it.

## Decision

1. **An event is a GET request to `/event`, with every field in the URL query**, for example:
   ```
   /event?kind=redeem&platform=twitch&user_id=123&user=SomeViewer&reward=Make+it+angry&amount=500&unit=points
   ```
2. **Only `kind` is required.** The other fields stay as drafted, plus a new `name` field for `custom` events.
3. **Empty values count as missing.**
4. **Unknown fields go into `extras`** and are logged, to help spot typos.
5. **Invalid events are rejected whole**, with a clear reason, e.g. an unknown `kind` or an amount that isn't a number.
6. **Valid events get an "accepted" reply immediately**, before they're processed.
7. **Text length and the queue of waiting events are capped**, so a chat flood can't overwhelm the beast.

Rejected:

* **POST with everything in the URL:** more correct for a request that changes something, but streamers couldn't test
  an event by opening its URL in a browser.
* **POST with a JSON body:** the cleanest format, but unsafe with Mix It Up's unescaped values.
* **A field for chatter roles (sub, VIP, moderator), for now:** Mix It Up provides them, but nothing uses them yet. An
  optional field can be added when a trigger needs it.

## Consequences

* A streamer can set up an event by pasting one URL into the bot, and test it in a browser.
* GET requests are easy for other websites to trigger from the streamer's browser. How the local endpoints are
  protected is a separate decision.
* A mistyped field name doesn't cause an error, only a log entry.
* An "accepted" reply means the event was valid, not that a trigger matched it.
