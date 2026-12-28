# 0054. Triggers live in ranked groups, each with its own decision mode

**Status:** Accepted (2026-12-27). Supersedes [ADR 0017](0017-triggers-are-ranked-by-their-order.md) and
[ADR 0018](0018-one-action-per-trigger.md). Amends [ADR 0007](0007-state-decided-by-pluggable-decision-modes.md),
[ADR 0010](0010-decision-modes-keep-their-own-state.md), [ADR 0014](0014-priority-levels-and-the-starter-mode-rules.md) and
[ADR 0029](0029-the-vote-meter-is-part-of-the-overlay.md).
Amended by [ADR 0057](0057-all-donations-count-the-same.md): donations have no minimum or maximum.

## Context

A trigger was an override, a high priority request or a low priority request, and one decision mode handled all requests. This built
in what beats what: overrides beat redeems, and redeems beat emotes. That's often what a streamer wants, but it should be theirs to
decide. One decision mode for everything was also too coarse. A streamer may want emotes to be a vote, a new redeem to replace the
one before, and raids and donations to be thanked one after another.

## Decision

1. **Every trigger is in a group.** A trait has a list of groups. Each has a name, a decision mode and its triggers in their order.
2. **The groups are ranked from top to bottom.** The highest group with something to show decides the trait's value. When it's done, a
   lower one shows again if it has time left.
3. **Time keeps running for a covered group,** in every decision mode. So a line of turns also moves on while it's covered.
4. **There are four decision modes:**
   * **Interrupt:** the newest request shows. When it ends, the one before shows again if it has time left. This was the instant mode.
   * **Replace:** the newest request shows, and the one before is lost.
   * **Take turns:** each request waits until the ones before are done, and then shows for its whole time. The line has no limit.
   * **Vote:** the value with the most votes shows, with the margin of ADR 0014.
5. **Overrides and priority levels are gone.** A higher group does the job of both. A trigger always sends a request.
6. **If one event fires several triggers, all of them count,** also in the same group. There, the higher trigger counts as the newest:
   * *Interrupt:* the higher one shows first, and then the lower one if it has time left.
   * *Replace:* only the higher one shows.
   * *Take turns:* both show, the higher one first.
   * *Vote:* an event is one vote, and it goes to the higher one's value.
7. **Cheers, raids and donations can have a maximum besides the minimum.** Since all matching triggers count now, this is how a streamer
   keeps "1 to 999 Bits" apart from "1,000+ Bits" in different groups.
8. **The minimum time for a value is a setting of each group.** It starts at 3 seconds for a vote and at 0 for *Interrupt* and
   *Replace*. *Take turns* has none. A higher group never waits for it.
9. **A trait has one vote meter.** It belongs to the group that shows now, if that's a vote. So it hides while a higher group shows. While no group shows, the highest vote that
   always shows its meter has it. When it shows is a setting of each vote, and its place on the screen is one of the trait.
10. **The sample beast has three groups:** "Thanks" (take turns) for a raid, "Redeems" (replace) and "Emotes" (vote).

Rejected:

* **Rules between pairs of triggers,** such as "this redeem beats that one": any order is possible, but it's easy to make a circle, and
  hard to see what happens.
* **One ranked list without groups:** simple, but it can't have a vote and a line of turns in the same beast.
* **A "ranked" decision mode,** where the higher trigger wins: two groups already do that.
* **A choice of how the groups themselves decide:** the ranking is the one rule that streamers can always rely on.
* **Only one trigger per event counts:** a donation could then not both be thanked and count as a vote.
* **Time that stands still for a covered line of turns:** thanks would appear long after the event, and time would work differently in
  one of the modes.

Left for later: groups inside groups, and a limit to the line of *Take turns*.

## Consequences

* The settings of the old kind can't be opened. The format stays at version 1 without a migration, as nothing was released with it.
* A lively chat can make a long line of turns. The streamer decides which events belong there.
* A decision mode gets all requests of one event at once, highest trigger first.
* Requests belong to their group, not to their trigger. Deleting or moving a trigger leaves what it already asked for.
