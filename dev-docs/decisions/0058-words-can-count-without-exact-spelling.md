# 0058. Words in chat can count without exact spelling

**Status:** Accepted (2026-12-29). Amends [ADR 0030](0030-the-words-of-a-message-count-as-emotes.md).

## Context

Since ADR 0030, a trigger for emotes compares its names with the words of a message. So it already works for ordinary words and for
keywords such as `!sleep`, but the admin page and the streamer docs only spoke of emotes.

Its rules also only suit emotes, whose names are always written the same way. A trigger on `happy` ignores "Happy" and "happy!",
which looks like a bug to a streamer who uses words.

## Decision

1. **It's a trigger for emotes or words,** and the admin page and the docs say so. The config file keeps the names `emotes`, so
   nothing needs a migration.
2. **Each of these triggers has a switch, "Ignore capital letters and punctuation",** off by default. It applies to all emotes and words
   of the trigger.
3. **With the switch on, a word counts if only punctuation or symbols surround the name:** "HAPPY!!" counts as `happy`, but "unhappy"
   and "happy-go-lucky" don't. If several names fit, the longest one counts, so `!sleep` isn't taken for `sleep`.
4. **Punctuation that's part of a name is still needed:** "sleep" doesn't count as `!sleep`.
5. **The config file has the switch only when it's on,** as `ignore_case_and_punctuation`. The format stays at version 1.

Rejected:

* **Only changing the wording:** the smallest change, but it invites streamers to use words, which then often don't count.
* **A separate type of trigger for words:** clearer to read, and it could allow phrases. But when a message has both an emote and a word,
  the order of the triggers would decide, and not which came last in the message.
* **Ignoring capital letters and punctuation everywhere:** some emotes are ordinary words apart from their capital letters, such as `EZ`.

## Consequences

* Existing beasts behave as before.
* Emotes that need exact spelling and words that don't have to be in separate triggers.
* Phrases still aren't possible, and the meaning isn't understood: "not happy" counts as `happy`.
* Version 1.0 can't open a beast or a beast pack that uses the switch. It can open all others.
