# 0040. Each rule can have a cooldown

**Status:** Accepted (2026-12-26).

## Context

A rule about the beast's state ([ADR 0037](0037-commands-are-run-by-rules-about-the-beasts-state.md)) can apply many times in a
short while. In the instant mode, a lively chat can change the mood every few seconds. An override also changes it twice: an
angry beast that a raid surprises for 5 seconds becomes angry again. Commands that post in chat or play sounds would become
spam.

Other commands come in pairs, such as one that turns the lights red when the beast becomes angry and one that turns them back
when it stops. If one of the two is skipped, the lights stay wrong.

## Decision

1. **Each rule can have a cooldown,** such as "at most once every 30 seconds". Matches during that time are skipped, not saved
   for later.
2. **It's off by default.** The admin GUI explains next to the field when to use it, and that it doesn't suit commands that come
   in pairs.
3. **The return from an override counts as a change** like any other, because the beast's state really changes.

Rejected:

* **No limit at all:** nothing would stop the spam.
* **Only running a command once the value has lasted for a while:** every reaction would come late. It can be added later as
  another type of condition.
* **Ignoring the return from an override:** it breaks pairs. The override turned the red lights off, and nothing would turn them
  back on.

## Consequences

* A rule without a cooldown never misses a change, so pairs stay correct by default.
* Streamers have to add a cooldown themselves to rules that would become spam.
