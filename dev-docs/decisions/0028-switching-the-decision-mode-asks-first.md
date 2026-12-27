# 0028. Switching the decision mode asks first

**Status:** Accepted (2026-12-23). Amends [ADR 0010](0010-decision-modes-keep-their-own-state.md), which gets a sixth
operation.
Amended by [ADR 0055](0055-groups-are-edited-in-the-triggers-tab.md): each group has its own decision mode, and the tab is gone.

## Context

Step 4 of the admin GUI edits the mood's decision mode and its settings. Switching to another mode starts fresh
([ADR 0010](0010-decision-modes-keep-their-own-state.md)): on stream, it drops everything chat has asked for, and Undo
can't bring that back. Changing only a mode's settings, such as the vote mode's margin, dropped the requests too, although
[ADR 0023](0023-each-item-is-saved-on-its-own.md) says that only switching does.

## Decision

1. **A Decision mode tab shows the mode and its settings in a form that's always open**, since there's only one item to
   edit. Save and Cancel only work once something was changed.
2. **Saving another mode asks for confirmation first**, and says what is lost. Overrides keep running.
3. **Changing only the settings doesn't ask**, applies at once and keeps all requests.
4. **Decision modes get a sixth operation:**
   ```
   change_settings(settings)   # other settings for the same mode
   ```
   The mode keeps its state and uses the new settings from then on.

Rejected:

* **Only a note in the form when another mode is chosen:** no extra click, but people often click Save on autopilot, and
  what chat asked for can't be brought back.
* **Carrying requests over to the new mode:** chat would lose nothing, but later modes, such as a charge meter, have no
  clear way to take them over (see ADR 0010).

## Consequences

* Undo after a switch starts fresh as well, without asking: it goes back to the old mode, but not to its requests.
* Each new mode must say what new settings mean for its state. A shared test checks that requests survive.
