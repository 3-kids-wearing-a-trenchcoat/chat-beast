# Chat Beast

An on-stream mascot that a streamer's chat controls collectively (moods driven by redeems, Bits, subs, raids,
donations, and emotes or words in chat). It runs alongside an existing stream bot (Mix It Up first) and renders as an
OBS Browser Source.

The developer docs in `dev-docs/` are the source of truth for scope, architecture and decisions. Start at
`dev-docs/README.md`, and read the relevant pages and ADRs before proposing designs or code.

## Current phase

The first end-to-end version, groups of triggers, the admin GUI, the vote meter and the Mix It Up integration are built: the Setup tab
offers files that connect its events, and rules in the Commands tab run its commands. A beast can be exported and imported as a
beast pack. Streamers install Chat Beast on Windows with an installer; 1.0.0, the first release, came out on 2026-12-28. What came after it and
what's left is in `dev-docs/roadmap.md`, and what works is in the status table in `dev-docs/README.md`.

- Treat discussion as hypothetical unless asked to commit to a decision.
- Don't build the next feature until explicitly asked.

## Working style

- Propose and explain changes before making them; edit once the user agrees or explicitly asks for the
  change.
- When there are multiple ways to proceed, summarize the pros and cons of each option before recommending
  one.
- Use American spelling in all documents and code.

## Branches and releases

- Work on `dev`. Never commit to `main` directly: it only changes through pull requests from `dev` (ADR 0047).
- Merging a change to the program into `main` publishes a new version to streamers. Before that, raise `__version__` in
  `src/chat_beast/__init__.py`, and add a section for the version to `CHANGELOG.md`, which becomes its release notes: a brief list
  for streamers of what's new and what's changed (ADR 0061). Changes to only docs or tests need neither.

## Stack

Decided in ADRs 0004 and 0005:

- Python 3.13 in a Conda environment, `chat-beast`, from `environment.yml` (conda-forge; docs-only and
  non-conda-forge packages under `pip:`). Add a library to `environment.yml` only when code first needs it.
- FastAPI + uvicorn + pydantic v2 in one local process; NiceGUI for the admin GUI. The core must not import
  NiceGUI.
- The overlay is plain HTML/CSS/JS: no framework, no npm, no build step.
- Playwright (Chromium) for headless checks and screenshots; PyInstaller and Inno Setup for the Windows
  installer, built on Windows (`tools/build_windows.py`).

## Documentation

Two audiences, two folders (ADR 0006):

- `docs/`: **streamer** docs, built into a site with MkDocs + Material (`mkdocs.yml`). Only what a streamer needs
  to use Chat Beast. A page for a feature is written once the feature works, not before.
- `dev-docs/`: **developer** docs as plain Markdown, not part of the site: architecture, standard events,
  integrations, roadmap, development setup and ADRs.

Rules:

- Chat Beast is for any streamer. Keep code and docs free of references to particular people, channels or characters.
- All project documents are Markdown in these folders, tracked in git. Never create claude.ai artifacts or
  Claude Docs for this project.
- The docs describe **intended** behavior. Where code doesn't match them, that's a bug: don't change the docs to
  match buggy code without asking.
- Each page describing behavior starts with one implementation-status alert (Implemented / Partially implemented /
  Not yet implemented; legend in `dev-docs/README.md`). Keep these, and the status table in `dev-docs/README.md`,
  accurate as code changes.
- Record design decisions as new ADRs in `dev-docs/decisions/` and add them to its index. ADRs aren't edited after
  being accepted, other than their status; a changed decision gets a new ADR that supersedes or amends the old
  one. Update the affected developer pages and `dev-docs/roadmap.md` to match.
- Use GitHub-flavored Markdown with GitHub alerts (`> [!NOTE]`) and Mermaid diagrams.
- When adding a page to `docs/`, add it to `nav` in `mkdocs.yml`. Pages in `docs/` must not link into `dev-docs/`
  (those links break on the site). After changing `docs/`, check with
  `conda run -n chat-beast mkdocs build --strict`.
- Commit document changes as they are made, one focused commit per change.

## Architectural invariants

These hold until an ADR says otherwise:

- **Scope:** the beast owns the character's state. Anything stream bots already solve (platform auth, OBS and
  avatar-software control, donations, hotkeys, channel-point management) stays in the bot (ADR 0001).
- **The core is source-agnostic.** It only sees standard events (`dev-docs/standard-events.md`). Bot-specific
  logic lives only in adapters (ADR 0002).
- **The config is versioned.** Every older beast and beast pack opens in every newer version: new settings are optional, and format
  changes come with migrations (ADR 0060).
- **Local endpoints bind to localhost only.** Neither our intake nor Mix It Up's API authenticates callers.
- **Mix It Up user-generated values go in URL query parameters, not request bodies** (Mix It Up doesn't escape
  body values; ADR 0003).

## Environment

- Development happens on Linux (Arch). Streamers and their bots (Mix It Up, Streamer.bot) are on Windows.
- Anything we build must be testable without a live stream or a Windows machine (simulate panel, plain HTTP).

## Terminology

Streamer-facing terms are defined in `docs/glossary.md`. Developer terms:

| Term | Meaning |
|---|---|
| Standard event | The normalized event format adapters send to the core |
| Beast event | A change of the beast's state that rules can react to (e.g. "mood changed") |
| Rule | A condition on the beast's state, and the command to run in the bot when it's met (ADR 0037). Streamers see it as a line in the Commands tab |
| Adapter / plugin | Per-bot translation to and from standard events: a *template plugin* (URL templates only) or a *code plugin* |
| Trigger | A rule matching standard events |
| Behavior | What a fired trigger does: send a request to its group |
| Group | Triggers of a trait with a name and a decision mode. Groups are ranked: the highest one with something to show wins (ADR 0054) |
| Trait | A piece of beast state chat can influence (the mood first; accessories later) |
| Request | Asks for a trait value; carries requester and lifetime (set on the trigger) |
| Decision mode | Per-group, pluggable rule turning live requests into the group's value (interrupt, replace, turns, vote; later charge meter, lottery). Code may call it a resolver; docs say "decision mode" (ADR 0007) |
| Beast pack | Exportable bundle of a beast's config and images |
