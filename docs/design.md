# Chat Beast — Design Doc

_Status: pre-implementation (groundwork). Last updated: 2026-12-17._

## 1. Overview

Chat Beast is an on-stream mascot whose state is controlled collectively by a streamer's chat. It runs
**alongside** the streamer's existing automation bot (Mix It Up, Streamer.bot, …) and implements only what
those bots don't: the character itself.

It isn't tied to one character or kind of stream: any streamer defines their own character, its moods, and what chat
does to it.

**Goals**

- A character overlay in OBS (Browser Source) whose state chat drives through redeems, Bits, subs, raids,
  donations and the content of chat messages, including emotes.
- Everything is streamer-defined: moods, images, triggers, weights. Nothing is pre-baked.
- Live next to existing stream bots instead of replacing them. Platform auth, donation platforms, OBS
  control, avatar-software control and hotkeys stay the bot's job.
- Easy setup: run one executable, paste a few URLs into the bot, add a Browser Source.

**Non-goals (for now)**

- Re-implementing what stream bots already do (platform auth, OBS control, channel-point management,
  alerts).
- A general-purpose automation engine. Chat Beast only maps events to beast behaviours.

## 2. Guiding principles

The project is meant to evolve: features, approach and scope may change as we learn. These principles keep
change cheap without over-engineering up front.

1. **Small, stable core.** One pipeline: event in → trigger match → behaviour → beast state → overlay
   render. Everything else plugs in around it.
2. **Registries, not a plugin framework.** Trigger types, behaviour types and bot adapters are each
   self-contained units registered in a list. Adding a capability means adding a unit, not editing the
   core. A formal third-party plugin system waits until someone needs it.
3. **The config is the contract.** Moods, triggers and settings are user data in a versioned format
   (`"version": 1`). Changing how something works means writing a migration, not breaking setups.
4. **The core is source-agnostic.** It only sees standard events and never knows which bot sent them
   (see §4).
5. **Vertical slices.** Build each feature thin and end to end (one redeem → one vote → image changes on
   stream) before widening any layer.
6. **Testable without a stream.** A simulate panel and plain HTTP endpoints let any event be faked, so
   development needs no live stream, Windows machine or running bot.

## 3. Architecture

### Responsibility split

The beast owns the **character's state**; the bot owns **everything else**.

| Concern | Owner |
|---|---|
| Twitch / YouTube / Kick connection and login | Bot |
| Donation platforms (Streamlabs, StreamElements, Ko-fi, …) | Bot |
| OBS control, avatar software, hotkeys | Bot |
| Channel-point rewards (create, fulfil, refund) | Bot |
| Moods, images, voting, forced moods | Beast |
| Mapping events → beast behaviours | Beast |
| Rendering the character (OBS Browser Source) | Beast |
| Reacting to beast state changes (e.g. scene change when angry) | Bot, triggered by beast events |

### Overview diagram

```
┌──────────────── Stream bot (Mix It Up first) ───────────────┐
│ Platforms, donations, OBS, avatar software, hotkeys, refunds│
└───────▲─────────────────────────────────────┬───────────────┘
        │ beast events                        │ platform events
        │ ("mood changed")                    ▼ (chat, redeem, cheer, ...)
┌───────┴────────────────── Chat Beast ───────────────────────┐
│  Adapters (per bot)  ──►  standard events                   │
│        │                                                    │
│        ▼                                                    │
│  Trigger matching ──► Behaviours ──► Beast state            │
│                                      (votes, forced moods)  │
│                                          │                  │
│        ┌─────────────────────────────────┤                  │
│        ▼                                 ▼                  │
│  Outbound beast events          Overlay server (localhost)  │
│  (via adapter → bot)            ├ /beast       OBS source   │
│                                 ├ /vote-meter  OBS source   │
│                                 └ /admin       settings GUI │
└─────────────────────────────────────────────────────────────┘
```

### Core pipeline

1. **Event in.** An adapter delivers a standard event (§4).
2. **Trigger match.** Every configured trigger whose conditions match the event fires.
3. **Behaviour.** Each fired trigger runs its behaviours, e.g. "vote for mood X with weight W for T
   seconds" or "force mood Y for T seconds".
4. **Beast state.** Votes, forced moods and the resulting current mood are updated.
5. **Render and notify.** The overlay gets the new state over a WebSocket, and a state change emits a beast
   event to the bot through its adapter.

The overlay pages are "dumb": they render whatever state they are pushed. The admin GUI is a web page
served by the same local process.

## 4. Standard event format and plugin model

### Why one format is feasible

Mix It Up, Streamer.bot, Firebot and similar bots don't invent events. They repackage the same
platform events from Twitch, YouTube, Kick and the donation services, so the meaning of an event is the
same whichever bot sends it. The bots differ only in naming, field detail and delivery. The beast also
needs only a small slice of what they provide, which keeps a common form realistic.

### Standard event (schema v1, draft)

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

- `kind` is the only required field: `chat | redeem | cheer | sub | raid | follow | donation | custom`.
- Every other field is optional. That is what absorbs differences between bots.
- `custom` events carry a name chosen by the streamer, so anything we never modelled can still drive the beast.
- `extras` is a flat string→string map. The core never interprets it, though a generic trigger condition
  ("field X contains Y") may check it. Fields that prove generally useful get promoted into the schema,
  with a schema version bump.

### Normalisation rules (resolved in adapters, never in the core)

| Difference between bots | Rule |
|---|---|
| Emote detail varies (names, objects, or none) | `emotes` is an optional list of names; emote triggers fall back to matching words in `text`. |
| Identity varies (ids vs names, per platform) | A voter is identified by platform + id, falling back to name. |
| Amounts mean different things (Bits, USD, EUR, points, gift counts) | Always `{value, unit}`; currencies are never converted; triggers set conditions on the unit. |
| Double events (mass gift + individual gifts) | The adapter decides what counts; the core assumes no duplicates. |
| Rewards identified by id or by name | Match on reward name. |
| Coverage (bot only forwards what the streamer set up) | The GUI shows recently received events so gaps are visible. |

### Plugin model

The beast's local HTTP intake accepts the standard format directly. That gives two kinds of plugin:

- **Template plugins:** for bots that can make web requests (Mix It Up, Streamer.bot, Firebot, SAMMI,
  scripts). The plugin is documentation plus URL templates the bot fills in. The beast needs no
  bot-specific inbound code.
- **Code plugins:** for bots that must be subscribed to (e.g. a Streamer.bot WebSocket subscription), and
  for **outbound** beast events (e.g. calling Mix It Up's API). This is a small module that translates to
  and from the standard form.

The core only ever sees standard events coming in and emits standard beast events going out.

## 5. First integration: Mix It Up

Mix It Up is the first target because real feedback can come soonest from streamers who use it.

**Key constraint:** Mix It Up's Developer API (`http://localhost:8911/api/v2`) is request/response only.
It can run commands, send chat and read users and counters, but it does not push events out. The direction
is therefore inverted compared with Streamer.bot.

**Inbound (Mix It Up → beast):** the streamer adds a **Web Request** action to each relevant Mix It Up
event command. The action sends a standard event to the beast's local endpoint:

```
http://localhost:<port>/event?kind=chat&platform=twitch&user_id=$userid&user=$username&text=$message&emotes=$messageemotes
```

| Mix It Up event | Useful special identifiers |
|---|---|
| Chat Message Received | `$message`, `$messageemotes` (comma-separated names), `$messageemotecount`, user identifiers |
| Twitch Channel Points Redeemed | `$rewardname`, `$rewardcost`, `$message` |
| Twitch Channel Bits Cheered | `$bitsamount`, `$message` |
| Subs / follows / raids | `$usersubmonths`, `$subsgiftedamount`, `$raidviewercount`, … |
| Generic Donation (+ per-service events) | `$donationsource`, `$donationamount` |

Recommended setup is **forward events, map in the beast**: about six generic forwarding actions, set up
once, with all mapping done in the beast's GUI. The beast's API also accepts direct calls
(e.g. `/vote?mood=angry`) for streamers who prefer to keep logic in Mix It Up.

**Outbound (beast → Mix It Up):** on a beast event such as "mood changed", the beast calls Mix It Up's API
to run a streamer-chosen command (`POST /commands/{id}`), passing `oldmood` and `newmood` as special
identifiers. The beast can list commands (`GET /commands`) for a dropdown in the GUI. This requires the
Developer API to be enabled in Mix It Up's Services page.

**Gotchas**

- Put user-generated values in the **URL**, not the body. Mix It Up URL-encodes identifiers in URLs but
  inserts them raw into the body, so a `"` in a chat message would break a JSON body.
- The Web Request action times out after 10 s. The beast acknowledges immediately and processes
  afterwards.
- Neither Mix It Up's API nor the beast's intake authenticates callers. Both must bind to localhost only.
- Mix It Up is Windows-only. Development happens on Linux, so end-to-end tests need a Windows VM or a
  Windows machine.

Sources: [Developer API](https://mixitup.bot/docs/reference/developer-api) ·
[Web Request action](https://mixitup.bot/docs/actions/web-request-action) ·
[Events](https://mixitup.bot/docs/events) · [Chat](https://mixitup.bot/docs/chat) ·
[Webhooks](https://mixitup.bot/docs/webhooks)

## 6. Initial capabilities

| Capability | Notes |
|---|---|
| **User-defined moods** | A mood is a name plus an image, defined by the streamer. Animated GIF/WebP/APNG works for free. |
| **Default mood** | Required; the beast falls back to it when nothing is active. |
| **Triggers** | Sources: redeems, Bits, subs, raids, donations, chat content (emote names or words/phrases), custom events. Each trigger has a vote weight and a vote lifetime. |
| **Emote voting** | Emotes in chat count as mood votes. An emote repeated within one message counts once. |
| **Vote model** | One active vote per chatter; their newest vote replaces the old one. Votes expire. The current mood is the highest live weighted tally, with hysteresis to avoid flicker. |
| **Forced / temporary moods** | A trigger can force a mood for N seconds, overriding the vote, e.g. surprised on raid or ecstatic on a big donation. |
| **Vote meter overlay** | An optional second Browser Source showing current tallies. |
| **Beast events to the bot** | A fixed set (at minimum "mood changed"), always emitted; the bot decides whether to react. No configuration UI in the beast. |
| **Admin preview** | The live overlay embedded in the settings GUI. |
| **Simulate panel** | Fire fake events of any kind from the GUI. |
| **Beast packs** | Export and import a character's config and images as one file. |

## 7. Deferred / out of scope for now

| Item | Reason |
|---|---|
| Speech bubble | Can be a regular OBS asset for now. |
| Idle animation (bob, breathing, blinking) | Nice to have, cheap; later. |
| Mood transition animations | Nice to have, cheap; later. |
| TTS (multiple providers, moderation, audio sync) | A project of its own. |
| TTS criteria profiles / mode stack with timeouts | Mostly matters once TTS exists. |
| Accessories / toggleable layers | Moderate effort; revisit once moods are solid. |
| Adapters beyond Mix It Up (Streamer.bot first) | After the Mix It Up path works end to end. |
| Native platform adapter (no bot) | Only if streamers without a bot ask for it. |

## 8. Open questions and risks

**Open questions**

- Development stack: Python backend + web frontend, or TypeScript end to end? Either way the overlay and
  GUI are web pages.
- Vote model details: how do weights combine with one vote per chatter (e.g. a redeem and an emote from
  the same chatter)? How are ties broken, and how strong is the hysteresis?
- Forced moods: when two overlap, does the latest win, or does each have a priority?
- Mix It Up specifics still to verify: the exact user-id identifier name (`$userid`?), whether Web Request
  actions may target localhost, whether commands can be exported/imported as a ready-made setup, and
  whether `$messageemotes` includes BTTV/7TV/FFZ emotes.
- What streamers need: which events and emotes they want to use, and how many are Affiliate/Partner
  (channel points and Bits).
- Local port choice and handling of a port conflict.
- Beast pack file format.

**Risks**

- Dependency on third-party bots whose APIs we don't control. Mitigation: isolate each bot in its adapter.
- Two programs to set up instead of one. Mitigation: ready-made URL templates, a setup page and a
  "recently received events" view.
- Normalisation edge cases (duplicate gift events, mixed currencies, missing ids) leaking into the core.
  Mitigation: the adapter rules in §4.
- Windows-only bots versus Linux development. Mitigation: HTTP-only integration, simulate panel, a
  Windows VM for end-to-end tests.

## 9. Next steps (groundwork before implementation)

- [ ] Choose the development stack.
- [ ] Finalise standard event schema v1 (fields, types, validation rules).
- [ ] Define config schema v1 (moods, triggers, behaviours, settings) and the migration approach.
- [ ] Define the beast's local HTTP/WebSocket API: event intake, overlay state stream, admin endpoints.
- [ ] Specify the vote model precisely (weights, expiry, per-chatter rule, tie-breaking, hysteresis).
- [ ] Verify the open Mix It Up details listed in §8.
- [ ] Talk to streamers: target events, emotes, desired moods, Affiliate status.
- [ ] Set up a Windows test environment for end-to-end testing with Mix It Up.
