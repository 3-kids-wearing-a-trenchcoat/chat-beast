# 0059. Packs say which version made them

**Status:** Accepted (2026-12-29). Amends [ADR 0052](0052-beast-packs-are-zip-files-with-their-own-tab.md).

## Context

A newer Chat Beast can save settings that an older one doesn't know, without a new format version, such as the switch of
[ADR 0058](0058-words-can-count-without-exact-spelling.md). The older one then refuses the beast pack with a list of "mistakes". That
looks like a broken pack, when the streamer only has to update.

## Decision

1. **Every pack says which version of Chat Beast made it,** also a backup.
2. **It's in a file of its own,** `made-with.json`, next to `beast.json`. Version 1.0.0 ignores files it doesn't know, but refuses a
   `beast.json` with unknown fields, so it can still open new packs that don't use anything new.
3. **The version is only mentioned if the pack can't be used and a newer version made it:** "This beast pack was made with Chat Beast
   1.2.0, and you have 1.1.0. Update Chat Beast to use it." This replaces the other message about its settings or images.
4. **Damaged and incomplete packs keep their own messages,** since updating wouldn't help.

Rejected:

* **A warning whenever the versions differ:** mostly a false alarm, as older packs keep working. After each update, all of the
  streamer's own backups would show it.
* **A "Made with" line in the preview:** harmless, but a detail that most people don't need.

## Consequences

* Version 1.0.0 still shows its old message, as it's already released. Packs it made don't say their version.
* The version isn't checked for truth: a pack can claim any. It only changes the message.
* A beast's folder doesn't say which version saved it, so going back to an older version of the program can still show the list of
  mistakes. The installer warns about that ([ADR 0053](0053-the-installer-recognizes-an-installed-version.md)).
