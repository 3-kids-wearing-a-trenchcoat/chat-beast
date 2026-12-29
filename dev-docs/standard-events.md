# Standard events

> [!NOTE]
> **Implemented.** The beast accepts standard events, and its rules run commands in Mix It Up, the only bot supported so far.

Every bot integration translates its events into one **standard event** format, so the core never knows which bot
an event came from ([ADR 0002](decisions/0002-source-agnostic-core-fed-by-standard-events.md)).

## Why one format works

Mix It Up, Streamer.bot, Firebot and similar bots don't invent events: they repackage the same platform events
(Twitch, YouTube, Kick) and donation-service events. An event means the same thing whichever bot sends it; the
bots differ only in naming, field detail and delivery. The beast also needs only a small slice of what they
provide: who, what kind, text, emotes, amount and reward name.

## Standard event (schema v1)

Inside the beast, an event looks like this:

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
* An `amount` has the `unit` triggers expect: `bits` for a cheer, `viewers` for a raid, `points` for a redeem, and a
  currency code such as `USD` for a donation, if it's known. Donation triggers don't look at the amount
  ([ADR 0057](decisions/0057-all-donations-count-the-same.md)).
* `custom` events carry a `name` chosen by the streamer, so anything we never modeled can still drive the beast.
* `extras` is a flat string-to-string map. The core never interprets it. A generic trigger condition ("field
  X contains Y") could check it later. Fields that prove generally useful are promoted into the schema, with a schema
  version bump.

## Sending an event

Bots send an event as a GET request to the beast's local `/event` endpoint, with every field in the URL query
([ADR 0011](decisions/0011-events-arrive-as-get-requests.md)):

```
/event?kind=redeem&platform=twitch&user_id=12345&user=SomeViewer&reward=Make+it+angry&amount=500&unit=points
```

| Query field | Event field |
|---|---|
| `kind`, `platform`, `text`, `reward`, `name` | The same name |
| `schema` | The same name. Not needed: without it, it's 1. |
| `user_id`, `user` | `user.id`, `user.name` |
| `emotes` | `emotes`, as a comma-separated list of names |
| `amount`, `unit` | `amount.value`, `amount.unit` |
| `label` | None. It says which of our ready-made URLs was used, and the Setup tab shows when each last arrived ([ADR 0036](decisions/0036-the-setup-tab-shows-what-arrived-since-the-start.md)). An unknown label goes to `extras`. |
| Anything else | `extras` (and logged, to help spot typos) |

* Empty values count as missing, and so do values that are only a placeholder the bot didn't fill in, such as `$message`:
  a `$`, then a letter, then only letters and digits ([ADR 0032](decisions/0032-unfilled-placeholders-count-as-missing.md)).
* An amount needs a unit, except for a donation, as most donations arrive without their currency.
* An invalid event, e.g. with an unknown `kind` or an amount that isn't a number, is rejected whole, with a clear
  reason.
* A valid event gets an "accepted" reply immediately, before it's processed.
* Text length and the queue of waiting events are capped.

## Normalization rules

Differences between bots are resolved in the adapters, never in the core:

| Difference between bots | Rule |
|---|---|
| Emote detail varies (names, objects, or none) | `emotes` is an optional list of names. Emote triggers always check the words in `text` too, since lists can be incomplete ([ADR 0030](decisions/0030-the-words-of-a-message-count-as-emotes.md)). That's also how they work for ordinary words ([ADR 0058](decisions/0058-words-can-count-without-exact-spelling.md)). |
| Platform names vary in upper and lower case | They're made lower case. |
| Identity varies (ids or names, per platform) | A requester is identified by platform and id, falling back to name (the vote mode's one-request-per-chatter rule relies on it). |
| Amounts mean different things (Bits, USD, EUR, points, gift counts) | Always `{value, unit}`; currencies are never converted; triggers with a minimum or maximum need the right unit. |
| Double events (a mass gift plus the individual gifts) | The adapter decides what counts; the core assumes no duplicates. |
| Rewards identified by id or by name | Triggers match on the reward name. |
| Coverage (a bot forwards only what the streamer set up) | The GUI shows recently received events, so gaps are visible. |

## Plugin model

The beast's local HTTP intake accepts standard events directly, as URLs. That gives two kinds of plugin:

* **Template plugins**, for bots that can make web requests (Mix It Up, Streamer.bot, Firebot, SAMMI, scripts):
  documentation and URL templates the bot fills in. The beast needs no bot-specific code for inbound events.
* **Code plugins**, for bots that must be subscribed to (e.g. Streamer.bot's WebSocket server) and for
  **outbound** beast events (e.g. calling Mix It Up's API): a small module that translates to and from the
  standard form.

The core only ever sees standard events coming in, and hands out what changed and which commands to run.

## Beast events

The core reports every change of a trait's value, such as **mood changed** (old mood, new mood). What reaches the bot is up to
the streamer: they set up rules, each with a condition on the beast's state and a command to run in the bot. Without rules,
nothing is sent ([ADR 0037](decisions/0037-commands-are-run-by-rules-about-the-beasts-state.md)). A rule holds its command's id and
name, which only the bot's adapter interprets ([ADR 0038](decisions/0038-a-rule-holds-its-commands-id-and-name.md)). The
command gets the trait's name, its old and new value, and any values the streamer added to the rule
([ADR 0039](decisions/0039-commands-get-the-change-and-the-streamers-own-values.md)). A rule can have a cooldown, so that its
command doesn't run too often ([ADR 0040](decisions/0040-each-rule-can-have-a-cooldown.md)), and a "Test" button in the admin
GUI runs it right away ([ADR 0041](decisions/0041-each-rule-can-be-tested-on-its-own.md)). If a command can't run, it's skipped,
and the admin GUI shows why ([ADR 0043](decisions/0043-commands-that-cant-run-are-skipped-and-shown.md)).
