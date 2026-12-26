# 0038. A rule holds its command's id and name

**Status:** Accepted (2026-12-26).

## Context

Each rule about the beast's state runs a command in the stream bot
([ADR 0037](0037-commands-are-run-by-rules-about-the-beasts-state.md)). Mix It Up identifies its commands by an id. The same
command recreated on another computer gets another id, so an id means nothing to someone else. The rules belong to the beast,
whose `beast.json` ([ADR 0016](0016-config-as-json-in-one-folder-per-beast.md)) will later be shared in beast packs.

## Decision

1. **The rule holds the command's id and its name,** in `beast.json`. The id decides what runs. The name is only for display,
   for example when the command no longer exists.
2. **The core never interprets the command.** Only the bot's adapter knows what the id means.
3. **A beast pack leaves the ids out and keeps the names as a hint.** A rule without an id does nothing until the streamer
   picks one of their own commands.

Rejected:

* **The commands in a separate settings file for this computer:** it cleanly separates what can be shared, but the two files
  have to stay in step when rules are edited, deleted or undone.
* **The name only:** it breaks when the command is renamed, and two commands can have the same name. A downloaded pack could
  also run a command just because the names match.

## Consequences

* Rules are saved and undone like everything else about the beast, and renaming a command in the bot doesn't break them. The
  name shown can be out of date until the commands are listed again.
* A downloaded pack can't run anything in the streamer's bot by itself.
* Copying a beast's folder to another computer by hand, without a pack, keeps ids that don't work there.
