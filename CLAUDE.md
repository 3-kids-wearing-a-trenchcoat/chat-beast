# Chat Beast

An on-stream mascot that a streamer's chat controls collectively (moods driven by redeems, Bits, subs, raids,
donations and emotes in chat). It runs alongside an existing stream bot (Mix It Up first) and renders as an
OBS Browser Source.

`docs/design.md` is the source of truth for scope, architecture and decisions. Read it before proposing
designs or code.

## Current phase

Pre-implementation groundwork. There is no code yet.

- Treat discussion as hypothetical unless asked to commit to a decision.
- Don't start implementing (scaffolding, dependencies, code) until explicitly asked.
- The development stack is not chosen yet; don't assume one.

## Working style

- Propose and explain changes before making them; edit once the user agrees or explicitly asks for the
  change.
- When there are multiple ways to proceed, summarize the pros and cons of each option before recommending
  one.
- Use American spelling in all documents and code.

## Documents

- All project documents are Markdown files under `docs/`, tracked in git. Never create claude.ai artifacts
  or Claude Docs for this project.
- When a decision is made or changed, update `docs/design.md` (and its open questions / next steps) to
  match.
- Commit document changes as they are made, one focused commit per change.

## Architectural invariants

These hold until `docs/design.md` says otherwise:

- **Scope:** the beast owns the character's state. Anything stream bots already solve (platform auth, OBS
  and avatar-software control, donations, hotkeys, channel-point management) stays in the bot.
- **The core is source-agnostic.** It only sees standard events (see design doc §4). Bot-specific logic
  lives only in adapters.
- **The config is versioned.** Format changes come with migrations, not breakage.
- **Local endpoints bind to localhost only.** Neither our intake nor Mix It Up's API authenticates callers.
- **Mix It Up user-generated values go in URL query parameters, not request bodies** (Mix It Up doesn't
  escape body values).

## Environment

- Development happens on Linux (Arch). Streamers and their bots (Mix It Up, Streamer.bot) are on Windows.
- Anything we build must be testable without a live stream or a Windows machine (simulate panel, plain
  HTTP).

## Terminology

| Term | Meaning |
|---|---|
| Beast | The on-screen mascot |
| Mood | A streamer-defined state with a name and an image |
| Standard event | The normalized event format adapters send to the core |
| Beast event | An event the beast emits to the bot (e.g. "mood changed") |
| Trigger | A rule matching standard events |
| Behavior | What a fired trigger does (vote for a mood, force a mood, ...) |
| Adapter / plugin | Per-bot translation to and from standard events (template or code plugin) |
| Beast pack | Exportable bundle of a beast's config and images |
