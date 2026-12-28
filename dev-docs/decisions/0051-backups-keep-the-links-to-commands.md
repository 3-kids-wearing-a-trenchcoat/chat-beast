# 0051. Backups keep the links to commands

**Status:** Accepted (2026-12-27).

## Context

A beast pack leaves out the ids of the bot's commands, so that a downloaded one can't run anything in the streamer's bot
([ADR 0038](0038-a-rule-holds-its-commands-id-and-name.md)). The automatic backups are packs too
([ADR 0050](0050-importing-a-beast-pack-replaces-the-beast.md)). Without the ids, the streamer would have to pick the command of
every rule again after restoring their own beast.

## Decision

1. **Backups keep the ids.** Everything comes back when one is restored.
2. **The admin GUI lists the backups** by date, each with a "Restore" button. Like importing, restoring backs up the current beast
   first and can be undone.
3. **Exporting leaves the ids out.**
4. **Importing removes any ids in the file,** whoever made it, even if it's a backup.
5. **Apart from the ids, a pack holds everything about the beast:** its traits and decision modes, layers and the images they use,
   triggers, rules, size and position, and the vote meter. The app settings
   ([ADR 0049](0049-three-app-settings-to-start-with.md)) aren't part of it.

Rejected:

* **No ids in any pack:** one simple rule, but the streamer's own beast comes back incomplete.
* **Ids in every pack:** nothing is lost, but shared packs hold ids that are useless to others, and a downloaded pack might run
  something.

## Consequences

* Whether ids are kept depends on how a file gets in, not on what it says about itself: only the files in the `Backups` folder are
  trusted.
* A backup that someone sends can't run anything if it's imported.
* Images that no layer uses, such as replaced ones, aren't in packs.
