# 0019. One trigger type for each kind of event

**Status:** Accepted (2026-12-20). Amended by [ADR 0057](0057-all-donations-count-the-same.md): donations have no minimum amount.

## Context

The beast accepts every kind of [standard event](../standard-events.md), but only emotes and redeems can set off a
trigger. Overrides are mostly meant for the others, such as raids and donations.

## Decision

1. **Each kind of event gets its own trigger type**, with only the conditions that make sense for it:

   | Type | Condition | Fields |
   |---|---|---|
   | `cheer` | Optionally, a minimum number of Bits | `minimum_bits` |
   | `raid` | Optionally, a minimum number of viewers | `minimum_viewers` |
   | `donation` | Optionally, a minimum amount in one currency | `minimum_amount` and `currency`, always together |
   | `sub` | None for now | |
   | `follow` | None | |
   | `custom` | The event's name, ignoring upper and lower case | `name` |

2. **With a minimum, an event without an amount, or with another unit, doesn't fire the trigger.** Without one, every
   event of that kind does.
3. **Currencies aren't converted.** Each currency needs its own trigger.

Rejected:

* **One generic trigger with a kind and any conditions:** the least code, but it allows nonsense, such as a follow with a
  minimum amount, and is harder to explain and to turn into a form.
* **Only raids for now:** the quickest way to see overrides work, but the other types are nearly identical and needed
  soon.

## Consequences

* Existing files stay valid, so the format's version doesn't change.
* Conditions for subs (months, tiers, gifts) wait until it's known what Mix It Up sends.
* Bots must send amounts with the expected units: `bits`, `viewers`, or the currency's code.
