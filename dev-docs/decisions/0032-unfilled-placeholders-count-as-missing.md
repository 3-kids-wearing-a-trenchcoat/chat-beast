# 0032. Unfilled placeholders count as missing

**Status:** Accepted (2026-12-25). Amended by [ADR 0057](0057-all-donations-count-the-same.md): the currency no longer matters, so the
admin GUI doesn't say that it's missing.

## Context

Mix It Up fills placeholders such as `$message` into the URLs it calls. When it has no value for one, because the event
doesn't know it or the value is empty, it leaves the placeholder's name in the URL
([Mix It Up integration](../mix-it-up-integration.md#gotchas)). The beast took that name for the value.

It matters most for donations. Not every donation service gives the currency, so a donation can arrive as 12.34
`$donationcurrency`. Then a trigger for donations of 5 USD or more doesn't fire, and nothing explains why.

## Decision

1. **A value that is only a placeholder counts as missing:** a `$` followed by letters and digits, and nothing else.
2. **The rule belongs to the Mix It Up adapter** ([ADR 0002](0002-source-agnostic-core-fed-by-standard-events.md)). It's
   applied to every event that arrives, because an event doesn't say which bot sent it.
3. **A donation without a currency still counts,** but only for triggers without a minimum amount. The admin GUI says that the
   currency is missing. An amount without a unit stays invalid for all other kinds of events.

Rejected:

* **Assuming a currency the streamer picks:** triggers with a minimum would work for every service, but donations in
  another currency would be counted wrongly, and it's one more setting. It can be added later if streamers need it.
* **Leaving it as it is:** no work, but streamers would see odd names such as `$donationcurrency` and wonder why nothing
  happened.

## Consequences

* Triggers with a minimum don't fire for donation services that don't give the currency.
* A chat message that consists only of something like `$hello` counts as having no text, so it can't fire a trigger.
