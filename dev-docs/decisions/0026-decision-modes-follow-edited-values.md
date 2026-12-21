# 0026. Decision modes follow edited values

**Status:** Accepted (2026-12-21). Amends [ADR 0010](0010-decision-modes-keep-their-own-state.md).

## Context

Saving an edit keeps the live requests ([ADR 0023](0023-each-item-is-saved-on-its-own.md)). Requests for a renamed mood
continue under its new name, and those for a deleted mood are dropped
([ADR 0024](0024-deleting-a-mood-asks-about-its-uses.md)). A decision mode keeps its own state, and nothing outside it can
reach the requests it holds.

## Decision

1. **Decision modes get a fifth operation:**
   ```python
   change_values(new_names)   # the trait's values were edited
   ```
   `new_names` gives the new name of every value that still exists, including the ones that weren't renamed. The mode
   drops whatever it holds for any other value.
2. **The shared helpers do the work** for modes that store requests or hold a value for a minimum time.
3. **A rename isn't a change of mood**, so it emits no beast event.

Rejected:

* **Giving each value a hidden, permanent id:** renaming would need nothing from the mode, but deleting still would, and
  ids would have to be stored in the config.
* **Restarting the mode and sending it the requests again:** their order and remaining time would have to come from the
  mode anyway.

## Consequences

* A shared test checks for every mode that requests follow a rename and disappear with a deleted value.
