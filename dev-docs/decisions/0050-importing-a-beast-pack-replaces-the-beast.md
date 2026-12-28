# 0050. Importing a beast pack replaces the beast

**Status:** Accepted (2026-12-27).

## Context

A beast pack holds a beast in one file, to back it up or share it. Chat Beast has exactly one beast, so importing a pack has to do
something with the one that's there.

## Decision

1. **The pack's beast replaces the current one.**
2. **Chat Beast shows what's in the pack and asks first:** its images, its moods and its number of triggers.
3. **The current beast is saved as a pack first,** automatically, in a `Backups` folder next to it. If that fails, nothing is
   replaced.
4. **Undo takes the import back,** as it does for other edits ([ADR 0023](0023-each-item-is-saved-on-its-own.md)).

Rejected:

* **A list of beasts to switch between:** nothing is replaced, and a streamer could have a beast per game or season. But it needs a
  page for managing beasts, and switching, renaming and deleting. Importing another pack does most of it, and the list can be
  added later with the same files.
* **Merging the pack into the current beast:** it could add single moods, but it's hard to understand with two moods of the same
  name, two sizes and a mix of triggers.

## Consequences

* There's still only one beast to explain.
* Exporting and importing work as backup and restore.
* The `Backups` folder grows with every import.
* The uninstaller's option to delete the beast has to delete the backups too.
