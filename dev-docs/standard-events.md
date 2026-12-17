# Standard events

> [!WARNING]
> **Not yet implemented.** This describes the planned design.

Every bot integration translates its events into one **standard event** format, so the core never knows which bot
an event came from ([ADR 0002](decisions/0002-source-agnostic-core-fed-by-standard-events.md)).

## Why one format works

Mix It Up, Streamer.bot, Firebot and similar bots don't invent events: they repackage the same platform events
(Twitch, YouTube, Kick) and donation-service events. An event means the same thing whichever bot sends it; the
bots differ only in naming, field detail and delivery. The beast also needs only a small slice of what they
provide: who, what kind, text, emotes, amount and reward name.

## Standard event (schema v1, draft)

```json
{
  "schema": 1,
  "kind": "redeem",
  "platform": "twitch",
  "user": { "id": "12345", "name": "SomeViewer" },
  "text": "make it angry pls",
  "emotes": ["PogChamp"],
  "amount": { "value": 500, "unit": "points" },
  "reward": "Make it angry",
  "extras": { "key": "value" }
}
```

* `kind` is the only required field: `chat`, `redeem`, `cheer`, `sub`, `raid`, `follow`, `donation` or `custom`.
* Every other field is optional. That is what absorbs differences between bots.
* `custom` events carry a name chosen by the streamer, so anything we never modeled can still drive the beast.
* `extras` is a flat string-to-string map. The core never interprets it, though a generic trigger condition ("field
  X contains Y") may check it. Fields that prove generally useful are promoted into the schema, with a schema
  version bump.

## Normalization rules

Differences between bots are resolved in the adapters, never in the core:

| Difference between bots | Rule |
|---|---|
| Emote detail varies (names, objects, or none) | `emotes` is an optional list of names; emote triggers fall back to matching words in `text`. |
| Identity varies (ids or names, per platform) | A requester is identified by platform and id, falling back to name (the vote mode's one-request-per-chatter rule relies on it). |
| Amounts mean different things (Bits, USD, EUR, points, gift counts) | Always `{value, unit}`; currencies are never converted; triggers set conditions on the unit. |
| Double events (a mass gift plus the individual gifts) | The adapter decides what counts; the core assumes no duplicates. |
| Rewards identified by id or by name | Triggers match on the reward name. |
| Coverage (a bot forwards only what the streamer set up) | The GUI shows recently received events, so gaps are visible. |

## Plugin model

The beast's local HTTP intake accepts the standard format directly. That gives two kinds of plugin:

* **Template plugins**, for bots that can make web requests (Mix It Up, Streamer.bot, Firebot, SAMMI, scripts):
  documentation and URL templates the bot fills in. The beast needs no bot-specific code for inbound events.
* **Code plugins**, for bots that must be subscribed to (e.g. Streamer.bot's WebSocket server) and for
  **outbound** beast events (e.g. calling Mix It Up's API): a small module that translates to and from the
  standard form.

The core only ever sees standard events coming in and emits standard beast events going out.

## Beast events

The beast emits a fixed set of events, at minimum **mood changed** (old mood, new mood). They're always emitted;
whether to react is up to the bot, so the beast needs no configuration for them.
