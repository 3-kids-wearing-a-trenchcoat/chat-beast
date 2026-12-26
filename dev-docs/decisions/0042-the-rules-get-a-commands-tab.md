# 0042. The rules get a Commands tab

**Status:** Accepted (2026-12-26).

## Context

Streamers set up rules that run commands in their stream bot
([ADR 0037](0037-commands-are-run-by-rules-about-the-beasts-state.md)). The admin GUI has tabs
([ADR 0020](0020-admin-gui-in-tabs-beside-the-live-beast.md)): the Triggers tab holds a ranked list, and the Setup tab connects
OBS and the stream bot ([ADR 0033](0033-a-setup-tab-for-obs-and-the-stream-bot.md)). For Mix It Up, the streamer also has to turn
on its Developer API once.

## Decision

1. **The admin GUI gets a "Commands" tab, right after Triggers.** Each rule is shown as a sentence, such as "When the mood
   becomes angry, run 'Red lights'", with buttons to edit and test it.
2. **The connection itself is part of the Setup tab:** how to turn on the Developer API, and whether the beast can reach it. If
   it can't, the Commands tab points there.
3. **Rules follow edited moods, like triggers do.** Renaming a mood updates its rules, and deleting one asks what to do with the
   rules that use it ([ADR 0024](0024-deleting-a-mood-asks-about-its-uses.md)).

Rejected:

* **A second list in the Triggers tab:** the order of the triggers matters and that of the rules doesn't, so two similar lists
  would be mixed up.
* **In the Setup tab:** it's for what is done once, while rules are added whenever there's a new mood or idea.

## Consequences

* Triggers are what the stream does to the beast, and commands what the beast does to the stream. The two tabs side by side show
  that.
* There's a seventh tab, which is empty for streamers who don't use commands.
