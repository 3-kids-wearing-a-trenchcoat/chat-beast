# 0037. Commands are run by rules about the beast's state

**Status:** Accepted (2026-12-26).

## Context

The beast can tell the stream bot about its state by running a command there
([ADR 0001](0001-run-alongside-an-existing-stream-bot.md), [ADR 0003](0003-mix-it-up-as-the-first-integration.md)). So far,
the plan was to report every change of mood and leave the rest to the bot. But not every streamer needs this, and those who
do usually care about certain changes only, such as the beast becoming angry.

## Decision

1. **The streamer sets up rules, each with a condition and a command to run.** Without rules, nothing is sent to the bot.
2. **Conditions only look at the beast's state,** not at what caused it.
3. **The rules are a list of their own,** separate from the triggers.
4. **Each condition has a type,** like triggers do ([ADR 0019](0019-one-trigger-type-per-kind-of-event.md)). The first type is
   "a trait changed", which can be narrowed to the value it changed from, the value it changed to, or both.

Rejected:

* **Conditions on the cause as well,** such as "angry because of a raid": the cause is often unclear. Many chatters win a vote
  together, and a value can change just because older requests expired.
* **A command as part of a trigger:** the bot sent the event, so it can already react to it by itself. It would also run when
  the beast doesn't change, such as when the vote goes another way.

## Consequences

* The rules work the same in every decision mode, and for traits added later.
* New kinds of conditions, such as "stayed angry for a minute", can be added as new types.
* An override changes the state twice: when it starts and when it ends. So an angry beast that is surprised for a moment
  becomes angry again.
* Still to be decided: where the chosen command is stored, what is passed to it, how repeats are limited, whether simulated
  events run commands, and how the rules are set up and problems are shown.
