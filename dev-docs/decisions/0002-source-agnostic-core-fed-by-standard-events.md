# 0002. A source-agnostic core fed by standard events

**Status:** Accepted (2026-12-17).

## Context

Chat Beast runs alongside a stream bot ([ADR 0001](0001-run-alongside-an-existing-stream-bot.md)), starting with
Mix It Up and adding others over time. The bots deliver events differently: Streamer.bot can be subscribed to over
a WebSocket, while Mix It Up can only call out through Web Request actions. Their field names and detail differ as
well.

They don't differ in meaning, though: they all repackage the same platform and donation-service events. And the
beast needs only a small slice of each event: who sent it, what kind it is, its text and emotes, an amount, and a
reward name.

## Decision

1. **The core only sees standard events.** Each bot has an adapter that translates its events into one standard
   format, and the core never knows which bot an event came from. The format is described in
   [Standard events](../standard-events.md).
2. **Only `kind` is required**; every other field is optional, which absorbs differences between bots.
3. **Differences are resolved in the adapters**, by the
   [normalization rules](../standard-events.md#normalization-rules): emote fallbacks, voter identity, amounts with
   units, duplicate events.
4. **Two kinds of plugin.** The local HTTP intake accepts the standard format directly, so a bot that can make web
   requests needs only URL templates (a *template plugin*). Code is needed only for bots that must be subscribed
   to, and for sending beast events back (a *code plugin*).
5. **A `custom` kind and an `extras` map** cover what the schema doesn't model. The core never interprets
   `extras`; useful fields are promoted into the schema, with a schema version bump.

Rejected:

* **Bot-specific logic in the core:** every new bot would touch the core, and bot quirks would spread through it.
* **Keeping each bot's raw event for triggers to read:** triggers would then depend on whichever bot sent the
  event.

## Consequences

* Adding a bot means adding an adapter, often just URL templates; the core doesn't change.
* Any bot or script that can send a web request works with the beast, even without a dedicated plugin.
* The schema is a contract: changing it means a version bump, and adapters must keep up.
* Edge cases (mixed currencies, missing ids, duplicate gift events) have to be handled carefully in each adapter.
