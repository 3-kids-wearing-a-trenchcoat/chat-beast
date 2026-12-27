# 0055. Groups are edited in the Triggers tab

**Status:** Accepted (2026-12-27). Amends [ADR 0027](0027-triggers-are-edited-in-one-ranked-list.md) and
[ADR 0028](0028-switching-the-decision-mode-asks-first.md).

## Context

The Triggers tab had three fixed groups, and the Decision mode tab had the settings of the one decision mode. With
[ADR 0054](0054-triggers-live-in-ranked-groups.md), streamers make their own groups, and each has its own decision mode.

## Decision

1. **The Triggers tab shows the groups in their order,** with the triggers inside them. Under a group's name, one sentence says what its
   decision mode does.
2. **Groups and triggers are both moved by dragging them, or with the arrow keys.** A trigger can go into any group.
3. **Clicking a group's name opens its form,** with its name, its decision mode and the settings of that mode. The Decision mode tab is
   gone.
4. **Another decision mode still asks first,** as it drops the group's requests. The other groups keep theirs. A group without triggers
   changes without asking.
5. **A new group goes to the top.** Without any group, triggers can't be added.
6. **A new trigger starts in the group that already has its kind of trigger,** or else in the highest one. The form can change that.
7. **Deleting a group with triggers asks what to do with them:** move them to another group, or delete them too. What the group was
   showing ends.
8. **"This never counts" now looks inside a group:** a higher trigger that reacts to the same events hides a lower one in *Replace* and
   *Vote*, and in *Interrupt* unless the lower one lasts longer. In *Take turns*, every trigger counts.
9. **"Any single chatter can set this off"** shows for emotes in a group above a vote, unless that group is a vote too.

Rejected:

* **A tab for groups beside the one for triggers:** each page is simpler, but what beats what can only be seen by looking at both.
* **Moving the triggers of a deleted group without asking:** they'd suddenly follow the rules of another group.

## Consequences

* The Live tab lists the test events under their groups, and names the group for each event that arrived.
