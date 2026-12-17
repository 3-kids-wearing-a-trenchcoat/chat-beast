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
- [ ] Specify the vote model precisely: weights, expiry, the per-chatter rule, tie-breaking, hysteresis
- [ ] Verify the open Mix It Up details (see [Open questions](#open-questions))
- [ ] Talk to streamers: the events, emotes and moods they want, and whether they're Affiliate/Partner
- [ ] Set up a Windows test environment for end-to-end tests with Mix It Up

## Starter set

The first features, built as vertical slices. Each one brings its streamer guide in [`docs/`](../docs/index.md).

| Capability | Notes |
|---|---|
| **User-defined moods** | A mood is a name and an image, defined by the streamer. Animated GIF/WebP/APNG works for free. |
| **Default mood** | Required; the beast falls back to it when nothing else is active. |
| **Triggers** | Sources: redeems, Bits, subs, raids, donations, chat content (emote names or words), custom events. Each trigger has a vote weight and a vote lifetime. |
| **Emote voting** | Emotes in chat count as mood votes. An emote repeated within one message counts once. |
| **Vote model** | One active vote per chatter; their newest vote replaces the old one. Votes expire. The current mood is the highest live weighted tally, with hysteresis against flicker. |
| **Forced moods** | A trigger can force a mood for N seconds, overriding the vote, e.g. surprised on a raid or ecstatic on a big donation. |
| **Vote meter overlay** | An optional second Browser Source showing the current tallies. |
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
| Accessories (toggleable image layers) | Moderate effort; revisit once moods are solid. |
| Integrations beyond Mix It Up (Streamer.bot first) | After the Mix It Up path works end to end. |
| A built-in platform connection, for streamers without a bot | Only if streamers ask for it. |

## Open questions

* **Vote model:** how do weights combine with one vote per chatter (e.g. a redeem and an emote from the same
  chatter)? How are ties broken, and how strong is the hysteresis?
* **Forced moods:** when two overlap, does the latest win, or does each have a priority?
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
