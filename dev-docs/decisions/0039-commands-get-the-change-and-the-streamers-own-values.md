# 0039. Commands get the change and the streamer's own values

**Status:** Accepted (2026-12-26).

## Context

A rule about the beast's state runs a command in the stream bot
([ADR 0037](0037-commands-are-run-by-rules-about-the-beasts-state.md)). It must be decided what the command is told. Streamers
also want to say what exactly should happen, without needing a separate command for every mood.

According to its docs, Mix It Up's [Developer API](https://mixitup.bot/docs/reference/developer-api) can run an existing command
and pass special identifiers to it. It has no way to run single actions, such as changing a scene or playing a sound, or to
create a command. It can send a chat message directly.

## Decision

1. **A command always gets the change:** the trait's name, its old value and its new value.
2. **The streamer can add named values of their own to each rule,** such as `message` = "RUN! It's furious!". One general command
   can then serve many rules.
3. **In Mix It Up, all of them are special identifiers that start with `beast`:** `$beasttrait`, `$beastold` and `$beastnew`, and
   for example `$beastmessage` for the streamer's own.
4. **A rule's action has a type,** like its condition. "Run a command" is the only one for now.

Rejected:

* **Who caused the change:** there's often no single person, as in a vote or when requests expire.
* **The current values of all other traits:** the mood is the only trait so far. They can be added later.
* **Sending chat messages directly, for now:** a command can do it too. It can be added later as another type of action.

## Consequences

* These names replace the `oldmood` and `newmood` that [ADR 0003](0003-mix-it-up-as-the-first-integration.md) gave as examples,
  and also fit traits added later.
* The streamer's own values can't be called `trait`, `old` or `new`.
* Still to be tested with Mix It Up: which names it accepts, what happens when one name begins with another, and which fields of
  its actions fill in such values.
