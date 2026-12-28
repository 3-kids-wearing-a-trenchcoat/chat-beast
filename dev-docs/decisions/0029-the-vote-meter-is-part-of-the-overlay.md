# 0029. The vote meter is part of the overlay, and triggers can bring it up

**Status:** Accepted (2026-12-24).
Amended by [ADR 0054](0054-triggers-live-in-ranked-groups.md): the meter hides while a higher group shows, and each vote says when it
shows.

## Context

The vote meter shows chat how a vote stands. It was planned as an optional second Browser Source. It must be possible to
turn it off, and streamers may want it only at certain times, such as when there are votes, or for one kind of vote but
not for another.

## Decision

1. **The meter is drawn on the overlay page**, next to the beast, so there's nothing to add in OBS
   ([ADR 0022](0022-the-overlay-covers-the-whole-stream.md)).
2. **It has its own size and position**, independent of the beast. They're set in the Position tab, like the beast's.
3. **The streamer chooses when it shows:** never, when there are votes (at least a number of them, 1 by default), or
   always. By default, it shows when there are votes.
4. **Each trigger says whether its votes bring up the meter.** They do by default. Overrides aren't votes, so they don't
   have this setting.
5. **Only votes that count at the moment can bring it up:** the ones on the highest priority level that has any.
6. **Once it's up, it shows all votes that count**, including those that don't bring it up. It stays until none of the
   votes that do are left, even if there are fewer than the minimum by then.
7. **It shows up to five values, most votes first**, and marks the trait's current one. That isn't always the first,
   because of the vote mode's margin.
8. **It stays up during an override**, since the vote continues underneath.
9. **The settings belong to the trait** and not to its vote mode, so they survive trying out another mode:
   ```json
   "meter": {
     "show": "votes", "minimum_votes": 1,
     "placement": { "width_percent": 20, "x_percent": 0, "y_percent": 100 }
   }
   ```
   On a trigger, `"brings_up_meter": false` turns it off.

Rejected:

* **A Browser Source of its own:** it could be placed differently in each scene, but it's a second source to set up, and
  its position couldn't be part of a beast pack.
* **Attaching it to the beast:** less to set up, but it could run off the screen, and would be hard to read once the
  beast can move around.
* **Showing only the votes that bring it up:** the winner might not have the most votes on screen, which looks rigged.
* **Hiding it as soon as there are fewer votes than the minimum:** it would flicker when votes hover around that number.

## Consequences

* Existing files stay valid, so the format's version doesn't change.
* The meter is in the same spot in every scene.
* A trigger action that shows the meter for a set time, such as for a redeem called "Show the votes", can be added later.
* A trigger's setting applies to its new votes. Votes that are already live keep what they had.
