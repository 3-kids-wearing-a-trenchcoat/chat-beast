# 0035. Twitch events by default, generic ones on request

**Status:** Accepted (2026-12-25).

## Context

Mix It Up has two versions of six of the ten events that the Setup tab offers
([ADR 0034](0034-mix-it-up-files-are-offered-in-one-list-of-events.md)): follows, raids, and new, renewed, gifted and mass
gifted subs. The Twitch version gives more details. The generic version covers several platforms, though not every platform
for every event. If a streamer connects both, both can run, and the beast counts the event twice.

## Decision

1. **The ready-made files use the Twitch events by default,** and the page looks as if there were no choice to make.
2. **A small, unobtrusive option switches to the generic events,** for streamers who are also on other platforms.
3. **The option covers all six events at once,** so that the two versions don't get mixed by accident. It says that
   events connected before have to be removed in Mix It Up, or they count twice.

Rejected:

* **Only Twitch events:** simpler, but follows, raids and subs from other platforms wouldn't reach the beast.
* **Only generic events:** one version for everyone, but with fewer details, which most streamers would lose for nothing.
* **Asking every streamer:** one more question during the setup, which most don't need.

## Consequences

* Six more files have to be made and tested. Only the generic sub event was tried so far.
* Redeems and cheers always use Twitch's events, and chat messages and donations have no Twitch version, so the option
  doesn't change which Mix It Up event those four use.
* All files must name the platform in the same way, since the beast tells chatters apart by platform too. A generic event
  says `Twitch` where our tested URLs say `twitch`.
