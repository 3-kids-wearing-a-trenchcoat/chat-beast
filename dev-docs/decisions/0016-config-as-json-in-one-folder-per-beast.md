# 0016. The config is JSON, in one folder per beast

**Status:** Accepted (2026-12-19). Amended by [ADR 0045](0045-the-installer-asks-where-the-beast-is-saved.md): on Windows,
the streamer chooses where the beast is saved.

## Context

A beast's traits, layers and triggers are user data in a versioned format. Streamers set them up in the admin GUI and
aren't expected to edit the file by hand: it stores what was done in the program. Only the first version, which has no
GUI yet, uses a hand-written file.

## Decision

**Format**

1. **The config is a JSON file with a version number**, for example:
   ```json
   {
     "version": 1,
     "traits": {
       "mood": {
         "values": ["neutral", "happy", "angry"],
         "default": "neutral",
         "mode": { "type": "vote", "margin_percent": 10, "minimum_seconds": 3 }
       }
     },
     "layers": [
       { "name": "beast", "images": [
         { "show": "neutral.png" },
         { "when": { "mood": "happy" }, "show": "happy.png" },
         { "when": { "mood": "angry" }, "show": "angry.png" }
       ] }
     ],
     "triggers": [
       { "type": "emotes", "trait": "mood", "priority": "low", "lasts_seconds": 30,
         "emotes": { "PogChamp": "happy", "BabyRage": "angry" } },
       { "type": "redeem", "reward": "Make it angry", "trait": "mood", "value": "angry",
         "priority": "high", "lasts_seconds": 120 }
     ]
   }
   ```
2. **One emote trigger holds a whole list of emotes**, so that the last linked emote in a message can be found in one
   place ([ADR 0014](0014-priority-levels-and-the-starter-mode-rules.md)).

**Location**

3. **Each beast has one folder**, in the user's app data folder: `beast.json` and an `images` folder. Images are copied
   in.
4. **App settings, such as the port, are in a separate file**, so sharing a beast doesn't share them.
5. **A start option can point to another folder**, for development and tests.

**Changes over time**

6. **Mistakes stop the beast from starting, with a clear message**, e.g. a trigger for a mood that doesn't exist or a
   missing image.
7. **Files from older versions are upgraded one version at a time**, after saving a backup.
8. **A file from a newer Chat Beast is refused**, never overwritten.
9. **Saving is all-or-nothing**, so a crash can't leave a half-written file.

Rejected:

* **YAML:** the easiest to read, but it needs a library, unquoted words like `on` and `no` can turn into true or false,
  and comments are easily lost when the GUI saves.
* **TOML:** readable and allows comments, but Python can only read it without a library, and it's awkward for nested
  lists such as the layers.

## Consequences

* JSON has no comments, so the sample config is explained in the docs rather than in the file.
* Moving or deleting an original image doesn't affect the beast.
* A beast pack can be little more than the beast's folder in one file.
* Renaming a mood means updating every rule and trigger that uses it, which the GUI must do.
