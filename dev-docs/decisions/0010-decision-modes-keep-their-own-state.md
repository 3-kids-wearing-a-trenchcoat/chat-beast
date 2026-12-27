# 0010. Decision modes keep their own state behind a small interface

**Status:** Accepted (2026-12-19). Amended by [ADR 0026](0026-decision-modes-follow-edited-values.md) and
[ADR 0028](0028-switching-the-decision-mode-asks-first.md), which each add an operation to the interface.
Also amended by [ADR 0054](0054-triggers-live-in-ranked-groups.md): overrides are gone, and an event's requests arrive together.

## Context

Each trait has one pluggable decision mode that turns requests into its value
([ADR 0007](0007-state-decided-by-pluggable-decision-modes.md)). The interface must suit the starter modes (instant,
vote) and the ones planned for later. Some of those need memory beyond the live requests: a charge meter has a level, and
a queue knows whose turn it is.

The options considered were a plain function that picks a value from live requests stored by the trait, an object that
keeps its own state, and a function that takes its state and returns the new one.

## Decision

1. **A decision mode is an object that keeps its own state**, with four operations:
   ```python
   request(request, now)   # a trigger sent a request
   tick(now)               # time passed
   value()                 # the chosen value, or None if nothing is active
   display()               # data for the mode's own overlay, or None
   ```
2. **A shared helper stores and expires live requests**, so modes that need this don't each implement it. Modes that
   don't keep requests, such as a charge meter, needn't use it.
3. **The trait handles the default.** When a mode's value is `None`, the trait uses its default value.
4. **The trait handles overrides.** A mode doesn't know about them and keeps running underneath, so requests made during
   an override still count when it ends.
5. **The trait filters invalid requests.** A mode never receives a value the trait doesn't have.
6. **Display data is specific to each mode.** The vote mode reports its tallies; the instant mode reports nothing. The
   beast overlay only uses the trait's final value.
7. **Switching a trait's mode starts fresh.** Requests held by the old mode are dropped.
8. **Randomness is passed in**, like time, so modes that use it can be tested.

Rejected:

* **A plain function over requests stored by the trait:** the simplest, but it doesn't fit modes with their own memory.
* **A function that takes and returns its state:** very predictable, but more ceremony in every mode for little gain.
* **Ignoring requests during an override:** viewers could spend channel points during a raid reaction and get nothing.
* **Carrying requests over when the mode changes:** what one mode holds has no clear meaning in another, such as a vote
  tally in a queue.

## Consequences

* Every mode must pass one shared test: once requests stop and enough time passes, its value returns to `None`. This
  catches a mode that forgets to expire requests and would leave the beast stuck.
* Adding a mode means writing one class, plus an overlay page if it has its own display.
* Changing modes during a stream loses the current votes.
