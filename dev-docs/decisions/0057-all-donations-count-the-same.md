# 0057. All donations count the same

**Status:** Accepted (2026-12-28). Amends [ADR 0019](0019-one-trigger-type-per-kind-of-event.md),
[ADR 0032](0032-unfilled-placeholders-count-as-missing.md) and [ADR 0054](0054-triggers-live-in-ranked-groups.md).

## Context

A donation trigger could have a minimum and a maximum amount in one currency. That needs donations to arrive with their currency.
Mix It Up's source code shows that it only passes on the currency for Tiltify and JustGiving, and not for Streamlabs, StreamElements,
Ko-fi, TipeeeStream and the others. So a trigger such as "5 USD or more" would never fire for most streamers.

## Decision

1. **A donation trigger has no conditions.** Every donation fires it, whatever its amount.
2. **The amount is still received,** and the Live tab shows it, with the currency if it's known. The Mix It Up file keeps sending both, so
   streamers won't have to import it again if amounts matter later.
3. **Conditions on the amount are deferred.** They're in the [roadmap](../roadmap.md#later).

Cheers and raids keep their minimum and maximum, as their units are always known.

Rejected for now:

* **A setting for the currency to assume when none arrives:** triggers with an amount would work for every service, but a donation in
  another currency would be counted wrongly.
* **An amount in any currency:** no new setting, but 5 yen would count the same as 5 dollars.
* **Keeping it as it was:** it works for two services, and looks broken with the others.

## Consequences

* A small donation gets the same reaction as a big one.
* A beast whose donation triggers have an amount can't be opened. The format stays at version 1 without a migration, as nothing was
  released with it.
