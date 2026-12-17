# Roadmap

What's planned, in order. Component status is in the [status table](README.md#implementation-status).

## Groundwork

Before implementation starts:

- [x] Choose the development stack ([ADR 0004](decisions/0004-python-stack.md),
  [ADR 0005](decisions/0005-conda-for-environments.md))
- [x] Set up the documentation ([ADR 0006](decisions/0006-documentation-for-two-audiences.md))
- [ ] Finalize standard event schema v1: fields, types, validation rules ([Standard events](standard-events.md))
- [ ] Define config schema v1 (moods, triggers, behaviors, settings) and how migrations work
- [ ] Define the beast's local HTTP/WebSocket API: event intake, overlay state stream, admin endpoints
- [x] Make how chat's requests are decided pluggable
  ([ADR 0007](decisions/0007-state-decided-by-pluggable-decision-modes.md))
- [ ] Specify the decision mode interface: what a mode receives, what it reports, what its display gets
- [ ] Specify the instant and vote modes precisely: hold times, weights, expiry, the per-chatter rule,
  tie-breaking, hysteresis
- [ ] Specify overrides: duration, and what happens when two overlap
- [ ] Verify the open Mix It Up details (see [Open questions](#open-questions))
- [ ] Talk to streamers: the events, emotes and moods they want, and whether they're Affiliate/Partner
- [ ] Set up a Windows test environment for end-to-end tests with Mix It Up

## Starter set

The first features, built as vertical slices. Each one brings its streamer guide in [`docs/`](../docs/index.md).

| Capability | Notes |
|---|---|
| **User-defined moods** | A mood is a name and an image, defined by the streamer. Animated GIF/WebP/APNG works for free. |
| **Default mood** | Required; the beast falls back to it when nothing else is active. |
| **Triggers** | Sources: redeems, Bits, subs, raids, donations, chat content (emote names or words), custom events. Each trigger sends requests with a weight and a lifetime, or overrides. |
| **Emote requests** | Emotes in chat count as mood requests. An emote repeated within one message counts once. |
| **Mood as the first trait** | The mood is decided by a decision mode the streamer chooses ([Architecture](architecture.md#traits-and-decision-modes)). |
| **Instant mode** | The latest request wins at once, optionally held for a minimum time. |
| **Vote mode** | One active request per chatter; their newest replaces the old one. Requests expire. The value is the highest live weighted tally, with hysteresis against flicker. |
| **Overrides** | A trigger can set a trait's value for N seconds, whatever its mode says, e.g. surprised on a raid or ecstatic on a big donation. |
| **Vote meter overlay** | The vote mode's display: an optional second Browser Source showing the current tallies. |
| **Beast events to the bot** | A fixed set (at minimum "mood changed"), always emitted ([Standard events](standard-events.md#beast-events)). |
| **Admin preview** | The live overlay embedded in the admin GUI. |
| **Simulate panel** | Fire fake events of any kind from the GUI. |
| **Beast packs** | Export and import a beast's config and images as one file. |

## Later

| Item | Why it waits |
|---|---|
| Speech bubble | Can be a regular OBS source for now. |
| Idle animation (bobbing, breathing, blinking) | Cheap, but not needed first. |
| Mood transition animations | Cheap, but not needed first. |
| Text-to-speech (several providers, moderation, audio sync) | A project of its own. |
| Text-to-speech profiles that switch on a timer | Mostly matters once text-to-speech exists. |
| Charge meter mode: requests fill a draining bar; a full bar switches the value for a while | After the starter modes. |
| Queue mode: each request gets its turn for a set time, in order | After the starter modes. |
| Lottery mode: a random pick, with chances in proportion to the requests | After the starter modes. |
| Further decision modes | Added as ideas come up ([ADR 0007](decisions/0007-state-decided-by-pluggable-decision-modes.md)). |
| Accessories (toggleable image layers), as further traits | Moderate effort; revisit once moods are solid. |
| Integrations beyond Mix It Up (Streamer.bot first) | After the Mix It Up path works end to end. |
| A built-in platform connection, for streamers without a bot | Only if streamers ask for it. |

## Open questions

* **Decision mode interface:** what a mode receives (requests, the passage of time), what it reports (the current
  value, data for its display), and whether modes keep their state when the streamer switches a trait's mode.
* **Vote mode:** how do weights combine with one request per chatter (e.g. a redeem and an emote from the same
  chatter)? How are ties broken, and how strong is the hysteresis?
* **Overrides:** when two overlap, does the latest win, or does each have a priority? Do requests that arrive
  during an override count once it ends?
* **Mix It Up details to verify:**
    * the exact name of the user id special identifier (`$userid`?);
    * whether Web Request actions may target `localhost`;
    * whether commands can be exported and imported, to ship a ready-made setup;
    * whether `$messageemotes` includes BTTV, 7TV and FFZ emotes.
* **What streamers need:** which events and emotes they want to use, and how many are Affiliate/Partner (channel
  points and Bits need it).
* **Local port:** which one, and what happens when it's taken.
* **Beast pack file format.**

## Risks

| Risk | Mitigation |
|---|---|
| We depend on third-party bots whose APIs we don't control. | Each bot is isolated in its adapter. |
| Two programs to set up instead of one. | Ready-made URL templates, a setup page and a "recently received events" view. |
| Normalization edge cases (duplicate gift events, mixed currencies, missing ids) leak into the core. | The adapter rules in [Standard events](standard-events.md#normalization-rules). |
| The bots are Windows-only; development is on Linux. | HTTP-only integration, the simulate panel and a Windows VM for end-to-end tests. |
| A Windows VM can't reach the host's `localhost`, which the localhost-only rule requires. | Run the beast inside the VM for end-to-end tests, which also tests the Windows build. |
| Antivirus false positives on PyInstaller builds. | Ship a folder build rather than a single file; consider Nuitka or code signing. |
