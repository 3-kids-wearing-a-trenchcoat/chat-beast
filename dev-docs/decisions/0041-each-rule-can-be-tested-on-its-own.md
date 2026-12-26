# 0041. Each rule can be tested on its own

**Status:** Accepted (2026-12-26).

## Context

Simulated events act on the real beast, and a connected bot reacts to the changes they cause
([ADR 0021](0021-simulated-events-act-on-the-real-beast.md)). That also tests the rules that run commands in the bot
([ADR 0037](0037-commands-are-run-by-rules-about-the-beasts-state.md)). But testing a rule such as "from sleepy to angry" that way
takes several steps, and if nothing happens, it isn't clear whether the condition or the command is the problem.

## Decision

1. **Each rule has a "Test" button** that runs its command right away, with the rule's own values and an old and new value that
   fit its condition.
2. **A test ignores the rule's cooldown** ([ADR 0040](0040-each-rule-can-have-a-cooldown.md)) and leaves the beast as it is.
3. **The button says that the command really runs,** and shows whether the bot accepted it.
4. **Changes caused by simulated events and "Back to default" run commands** like any others, as ADR 0021 already implies.

Rejected:

* **Only the simulate buttons:** nothing to build, but it's hard to find out why a rule doesn't work.
* **A switch that pauses all commands as well:** it's easy to forget that it's off, and then the commands silently don't run
  during a stream.

## Consequences

* One click checks the connection to the bot, the command and its values.
* A test can post in chat or change the scene.
* Mix It Up only confirms that it received the request, not that the command worked. The streamer checks the effect.
