# 0043. Commands that can't run are skipped, and the admin GUI shows it

**Status:** Accepted (2026-12-26).

## Context

A rule's command ([ADR 0037](0037-commands-are-run-by-rules-about-the-beasts-state.md)) can't run if the stream bot is closed, its
API is turned off, or the command was deleted. The beast has to carry on regardless, and the streamer should find out.

## Decision

1. **A command that can't run is skipped.** It isn't tried again.
2. **The rule shows what went wrong,** in the Commands tab ([ADR 0042](0042-the-rules-get-a-commands-tab.md)), such as "Mix It Up
   isn't running" or "'Red lights' no longer exists".
3. **The side panel shows a short warning until a command works again,** since it's visible whichever tab is open.
4. **Nothing about it shows on stream,** and the beast isn't affected.

Rejected:

* **Only writing it to the log:** streamers would hardly ever notice.
* **Trying again for a while:** commands are reactions to a moment, and a late one often doesn't fit anymore. If the bot received
  a request but its answer got lost, the command would also run twice.

## Consequences

* If one of two commands that belong together is missed, the streamer has to put things right, for example with the rule's
  "Test" button ([ADR 0041](0041-each-rule-can-be-tested-on-its-own.md)).
* Mix It Up doesn't report whether a command worked, so only failures to reach it and refused requests are shown.
