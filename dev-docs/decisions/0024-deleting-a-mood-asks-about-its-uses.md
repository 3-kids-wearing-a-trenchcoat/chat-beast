# 0024. Moods are edited as cards, and deleting one asks about its uses

**Status:** Accepted (2026-12-21).

## Context

Step 2 of the admin GUI edits moods and their images. Triggers and the rules for images refer to moods by name
([ADR 0016](0016-config-as-json-in-one-folder-per-beast.md)), so renaming or deleting a mood affects everything that uses
it. A popular mood may be used by many emotes and redeems.

## Decision

1. **A Moods tab shows a card for each mood**, with its image and name, and marks the default one. A card opens the
   mood's form, and a button adds a mood.
2. **A mood needs a name and an image.** The chosen image file is copied into the beast's folder.
3. **Renaming a mood updates everything that uses it.** Live requests and overrides for it continue under the new name.
4. **The default mood can't be deleted.** Another mood must be made the default first.
5. **Deleting a mood that triggers use lists those uses and asks what to do:** switch them all to another mood, or delete
   them too.
6. **Deleting the uses removes only what refers to the mood.** An emote trigger loses the emotes linked to it, and is
   itself deleted only if none are left.
7. **Undo brings all of it back** in one go ([ADR 0023](0023-each-item-is-saved-on-its-own.md)).

Rejected:

* **Refusing to delete a mood that's in use:** the simplest, but changing every trigger by hand first is tedious.
* **Always deleting the triggers too:** quick, but it loses their setup when the streamer only wants to replace the mood.

## Consequences

* A mood's name can't be the only thing that identifies it during an edit: the running beast must be told that a mood was
  renamed, or it would drop its requests as belonging to a deleted one.
* The forms cover one layer with one image per mood, which is all that's built so far. Layers and combinations of traits
  will need more ([ADR 0015](0015-images-chosen-by-layers-with-rules.md)).
