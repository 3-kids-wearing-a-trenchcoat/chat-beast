# 0052. Beast packs are ZIP files, with their own tab

**Status:** Accepted (2026-12-27). Amended by [ADR 0059](0059-packs-say-which-version-made-them.md).

## Context

Streamers export and import beast packs, and restore backups
([ADR 0050](0050-importing-a-beast-pack-replaces-the-beast.md), [ADR 0051](0051-backups-keep-the-links-to-commands.md)). That
needs a place in the admin GUI and a file format. A pack can come from anyone.

## Decision

1. **The admin GUI gets a "Backup & share" tab,** just before Setup: exporting, importing and the list of backups.
2. **A pack is a ZIP file named `.beastpack`.** It has the same content as the beast's folder: `beast.json` and an `images` folder.
3. **A pack is checked like an uploaded image and a beast's folder are,** before anything is replaced. Files that the beast doesn't
   use are ignored, and the images get names chosen by Chat Beast.

Rejected:

* **A section in the Setup tab:** no new tab, but Setup is about connecting other programs and the program itself, and the list of
  backups would make it long.
* **Buttons beside the live beast:** always visible, but rarely used, and "Import" would be next to buttons used during a stream.
* **Naming it `.zip`:** streamers might unpack it first.

## Consequences

* The format needs no version of its own: `beast.json` has one, so packs from older versions are upgraded, and ones from newer
  versions are refused with a clear message.
* Double-clicking a pack does nothing for now.
