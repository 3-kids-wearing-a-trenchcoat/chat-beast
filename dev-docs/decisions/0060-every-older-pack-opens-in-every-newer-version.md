# 0060. Every older pack opens in every newer version

**Status:** Accepted (2026-12-29).

## Context

Beasts, backups and beast packs all go through the same step that upgrades old formats
([ADR 0016](0016-config-as-json-in-one-folder-per-beast.md)). So far no upgrade was needed. Now that 1.0.0 is released, streamers have
files that later versions have to open, and it was open which changes need an upgrade.

Raising the format version has a cost: older versions then refuse every new pack, even one that uses nothing new.

## Decision

1. **Every pack from an older version opens in every newer one,** and its beast behaves as before. Breaking this is a decision of its
   own, and a reason to raise the left version number.
2. **A new setting is optional, and left out of the file until the streamer uses it.** Then no upgrade is needed, and older versions can
   still open beasts that don't use it.
3. **The format version is only raised when that isn't enough,** together with an upgrade function. The cases are in
   [Architecture](../architecture.md#changing-the-config-format).
4. **The tests keep a pack that 1.0.0 really made,** and get another one for each release that changes what packs contain.
5. **Upgrades are silent.** Streamers don't have to do anything about them.

Rejected:

* **Raising the format version with each new setting:** simple to follow, but it splits streamers into groups that can't share packs.
* **Writing old packs for the tests by hand:** they would show what we think a version wrote, not what it did.

## Consequences

* Upgrade functions are never deleted, since a pack can be of any age.
* A forgotten upgrade makes a test fail, as long as the kept packs use the setting that changed.
