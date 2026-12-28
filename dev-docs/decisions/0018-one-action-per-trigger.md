# 0018. A trigger has one action: a request or an override

**Status:** Superseded by [ADR 0054](0054-triggers-live-in-ranked-groups.md) (accepted 2026-12-20).

## Context

Triggers can only send requests so far. [ADR 0017](0017-triggers-are-ranked-by-their-order.md) settles which override
wins, but not how a trigger is told to send one, or whether one trigger can do several things. For example, a raid could
show surprised for 5 seconds and also request happy for 5 minutes.

## Decision

1. **Each trigger has one action**: it sends either a request or an override. Doing both takes two triggers.
2. **The action is an optional `action` field**, `"request"` by default:
   ```json
   { "type": "redeem", "reward": "Scare it", "trait": "mood", "value": "surprised",
     "action": "override", "lasts_seconds": 5 }
   ```
3. **Every override has a duration**, in the same `lasts_seconds` field as a request's lifetime. There's no maximum, and
   no override that lasts forever.
4. **An override with a `priority` is a mistake in the config**, reported with a clear message, as its rank does that
   job.
5. **Any type of trigger can send overrides**, including emotes.

Rejected:

* **Several actions per trigger:** the condition is entered only once, but the trigger would belong to two groups of the
  ranked list at the same time, which makes its rank unclear.
* **Overrides in a list of their own:** every type of trigger would need to be supported in two places.

## Consequences

* Existing files stay valid, so the format's version doesn't change.
* The same condition is sometimes entered twice, and changed twice. The admin GUI can offer to duplicate a trigger.
* An emote override lets a single chatter bypass a vote. The admin GUI should warn about it.
* The beast can't get stuck in an override.
