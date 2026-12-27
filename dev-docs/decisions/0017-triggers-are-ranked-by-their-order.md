# 0017. Triggers are ranked by their order in the list

**Status:** Superseded by [ADR 0054](0054-triggers-live-in-ranked-groups.md) (accepted 2026-12-20).

## Context

Overrides ([ADR 0007](0007-state-decided-by-pluggable-decision-modes.md)) can overlap: a raid arrives while the beast
is still reacting to a big donation. It wasn't decided which one shows.

Requests had a similar gap. One event can fire several triggers for the same trait: a cheer of 5,000 Bits matches both
"1,000 Bits or more" and "any cheer". [ADR 0014](0014-priority-levels-and-the-starter-mode-rules.md) doesn't say which
counts. In the first version, the beast shows the first one until its minimum time is over, and then usually switches to
the second.

Both need an order in which two triggers can't tie, and which streamers can see and change.

## Decision

1. **Every trigger has a rank: its position in the list of triggers.** Higher in the list wins. Ranks only matter
   between triggers for the same trait.
2. **The list has three groups**, and a higher group always beats a lower one:

   | Group | Between different events | When one event fires several triggers |
   |---|---|---|
   | Overrides | The higher rank wins | The higher rank wins |
   | High-priority requests | The decision mode decides | The higher rank wins |
   | Low-priority requests | The decision mode decides | The higher rank wins |

3. **An event gives each trait at most one override and one request**: for each, the one from the highest group, and
   within it the highest rank. It can give both, e.g. surprised for 5 seconds and a request for happy for 5 minutes.
4. **Overrides have no priority level.** Their rank does that job.
5. **An override's time keeps running while a higher one covers it.** If it has time left afterwards, it shows again.
6. **A trigger has at most one live override.** Firing again replaces it and restarts its time, so repeats don't add up.
7. **Overrides ignore the decision mode's minimum time.** They show immediately, and when the last one ends, the trait
   goes to what its mode says at that moment.
8. **In the admin GUI, a new trigger is added at the top of its group.** Streamers drag triggers to change their rank;
   dragging between the two request groups changes the priority level.

Rejected:

* **The newest override wins:** reacts to everything at once, but a small reaction interrupts a big one, and streamers
  can't change that.
* **Priority levels for overrides, with the newest winning on each level:** protects big reactions, but with only two
  levels, most overrides would still be equal.
* **A queue of overrides:** everyone gets their full moment, but reactions come late, and many gifted subs would build up
  a long backlog.
* **Ranks between requests from different events:** in the instant mode, a redeem would have no effect while a higher one
  is active. In the vote mode, one vote from a higher trigger would beat any number from a lower one.

## Consequences

* The config format stays the same for ranks: `triggers` is already an ordered list
  ([ADR 0016](0016-config-as-json-in-one-folder-per-beast.md)). The groups follow from each trigger's settings.
* A general trigger above a specific one hides it: with "any cheer" above "1,000 Bits or more", the second never wins.
  The admin GUI should warn about this.
* An override can be missed entirely, if it runs out while a higher one shows. Short reactions are best placed above
  long ones.
* An override with little time left can show again only briefly. If that looks bad in practice, it can be skipped.
