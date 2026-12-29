# 0030. The words of a message always count as emotes

**Status:** Accepted (2026-12-24). Amended by [ADR 0058](0058-words-can-count-without-exact-spelling.md).

## Context

A chat event has the message's text and, optionally, a list of its emotes. Emote triggers used the list, and only looked at
the words in the text when the list was empty, for bots that don't list emotes.

Tests with Mix It Up showed that a list can also be incomplete: it never has 7TV emotes, and has BetterTTV and
FrankerFaceZ ones only if the streamer turned them on ([Mix It Up integration](../mix-it-up-integration.md)). For
`Kappa EZ`, the beast received only `Kappa`, so a trigger on the 7TV emote `EZ` didn't fire, although it did for `EZ` alone.

## Decision

1. **Emote triggers always look at the words in the text.** A word counts if it's exactly the emote's name, including
   upper and lower case. The last one linked to a value counts, as before.
2. **If no word is linked, the listed emotes are used**, for bots that send no text, or write emotes differently in it.

Rejected:

* **A "match as a word" switch for each emote:** more precise, but the streamer would have to know which emotes their bot
  doesn't list.
* **Keeping the old rule and explaining it to streamers:** 7TV emotes would work in some messages and not in others, which
  looks like a bug.

## Consequences

* 7TV, BetterTTV and FrankerFaceZ emotes work without any setup in the bot.
* An ordinary word spelled exactly like a linked emote counts too. That was already so in messages without emotes.
* The list of emotes matters less, but bots should still send it.
