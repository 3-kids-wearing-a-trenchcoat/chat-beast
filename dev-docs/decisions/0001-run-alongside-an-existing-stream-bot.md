# 0001. Run alongside an existing stream bot

**Status:** Accepted (2026-12-17), amended by [ADR 0007](0007-state-decided-by-pluggable-decision-modes.md):
voting and forced moods become one decision mode and overrides.

## Context

The first idea was a self-contained program: it would connect to Twitch itself (login, EventSub, chat), talk to
donation platforms, control OBS and avatar software, read messages aloud, and show the mascot.

Most of that is already done, maturely, by stream automation bots that streamers already run: Streamer.bot,
Firebot, Mix It Up and SAMMI. They handle platform logins for Twitch, YouTube and Kick, donation services, OBS and
avatar software control, hotkeys and channel-point management. A self-contained program would spend most of its effort
re-implementing them, and streamers would compare it against them.

What these bots lack is the character: a persistent mascot whose state chat controls collectively, with voting,
streamer-defined moods and emote-driven reactions.

## Decision

Chat Beast runs **alongside** an existing stream bot and implements only the character:

1. **The beast owns the character's state:** moods, images, voting, forced moods and rendering the overlay.
2. **The bot owns everything else:** platform connections, donations, OBS and avatar software, hotkeys and
   channel points.
3. **Mapping events to beast behaviors lives in the beast.** Bots forward events, and the streamer maps them to
   behaviors in the beast's GUI, because voting, vote lifetimes and forced moods are beast-specific ideas that
   would be awkward to build from generic bot actions. The beast also accepts direct calls (e.g. "vote angry"),
   for streamers who prefer to keep their logic in the bot.
4. **The beast emits its own events** (e.g. "mood changed") so the bot can react with its own tools, such as a
   scene change when the beast gets angry.

Rejected:

* **A self-contained program:** months of work on solved problems, in competition with mature, free tools.
* **The beast as a passive display driven only by bot actions:** simpler, but voting and timed moods would have to
  be rebuilt from each bot's generic actions, differently for every bot.

## Consequences

* The scope shrinks to the parts that are new: no platform logins, donation integrations, OBS control or hotkeys.
* Multi-platform support (YouTube, Kick) and donation services come through the bot.
* Streamers run two programs and connect them, so setup has to be made easy (URL templates, a setup page).
* Chat Beast depends on third-party bots' APIs, which it doesn't control; see
  [ADR 0002](0002-source-agnostic-core-fed-by-standard-events.md) for how that's contained.
