# 0027. Triggers are edited in one ranked list

**Status:** Accepted (2026-12-23). Amends [ADR 0023](0023-each-item-is-saved-on-its-own.md) for deleted triggers.
Amended by [ADR 0055](0055-groups-are-edited-in-the-triggers-tab.md): streamers make their own groups.

## Context

Step 3 of the admin GUI edits the triggers. Their order is their rank, in three groups
([ADR 0017](0017-triggers-are-ranked-by-their-order.md)), and each one is saved on its own, except that dragging applies
on release ([ADR 0023](0023-each-item-is-saved-on-its-own.md)). It wasn't decided how the list looks, and how a trigger
is edited.

## Decision

1. **A Triggers tab shows one list with the three groups**: overrides, high priority and low priority.
2. **Each trigger reads like a sentence**, such as "Raid of 10+ viewers → surprised for 5 s". Clicking it opens its form.
3. **The form follows the sentence**: when this happens, change the mood to, for how long, and as an override or a high or
   low priority request. It only shows the fields that suit the kind of event.
4. **Triggers can be dragged within their group, and between high and low priority.** Dragging into or out of the
   overrides isn't possible: that's changed in the form.
5. **A new trigger goes to the top of its group**, and so does one that the form moves to another group.
6. **The form can duplicate and delete a trigger.** Deleting doesn't ask for confirmation, since Undo brings it back.
7. **Warnings show on the trigger and never block saving.** There are two: a trigger that never counts because a more
   general one ranks above it, and an emote override, which lets a single chatter bypass a vote.
8. **Deleting a trigger ends its live override.** Without a trigger, the override has no rank. Its requests stay.

Rejected:

* **Sections for each kind of event:** easier to find a trigger, but it hides the ranking between kinds.
* **A table edited in place:** fast for many small changes, but too wide to fit beside the beast, each kind has other
  fields, and it doesn't fit saving with a form.
* **Dragging into the overrides:** a slip could turn a request of 2 minutes into an override of 2 minutes on stream.

## Consequences

* The first change to the triggers sorts them by group in the config file. This doesn't change which one wins.
* Related triggers, such as all redeems, can be far apart in a long list. A search or filter can be added if needed.
* Undo brings back a deleted trigger, but not the override it had going.
