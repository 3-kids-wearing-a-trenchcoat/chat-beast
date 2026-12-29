# Architecture

> [!IMPORTANT]
> **Partially implemented.** Events change the beast's mood with triggers in groups that decide in different ways, and the
> overlay shows it. The streamer's rules run commands in Mix It Up. Images have no attachment points. See the [status table](README.md#implementation-status).

Chat Beast is an on-stream mascot whose state is controlled collectively by a streamer's chat. It runs
**alongside** the streamer's existing automation bot (Mix It Up, Streamer.bot, …) and implements only what those
bots don't: the character itself ([ADR 0001](decisions/0001-run-alongside-an-existing-stream-bot.md)).

It isn't tied to one character or kind of stream: any streamer defines their own character, its moods, and what chat
does to it.

## Goals

* A character overlay in OBS (Browser Source) whose state chat drives through redeems, Bits, subs, raids,
  donations and the content of chat messages, including emotes.
* Everything is streamer-defined: moods, images, triggers, what beats what, and how chat's requests are decided. Nothing is
  pre-baked.
* Live next to existing stream bots instead of replacing them.
* Easy setup: run an installer, import a few files into the bot, add a Browser Source.

Non-goals, for now: re-implementing what stream bots already do (platform login, OBS control, channel-point
management, alerts), and a general-purpose automation engine. Chat Beast only maps events to beast behaviors.

## Responsibilities

The beast owns the **character's state**; the bot owns **everything else**.

| Concern | Owner |
|---|---|
| Twitch / YouTube / Kick connection and login | Bot |
| Donation platforms (Streamlabs, StreamElements, Ko-fi, …) | Bot |
| OBS control, avatar software, hotkeys | Bot |
| Channel-point rewards (create, fulfill, refund) | Bot |
| Moods, images, groups of triggers, decision modes | Beast |
| Mapping events to beast behaviors | Beast |
| Rendering the character (OBS Browser Source) | Beast |
| Deciding which command runs when the beast's state changes | Beast |
| What the command does (e.g. a scene change when the beast gets angry) | Bot |

## Overview

```mermaid
flowchart TB
    subgraph Bot["Stream bot (Mix It Up first)"]
        BotWork["Platforms, donations, OBS,<br/>avatar software, hotkeys, refunds"]
    end
    subgraph Beast["Chat Beast"]
        Adapters["Adapters (one per bot)"] -->|standard events| Triggers["Trigger matching"]
        Triggers -->|requests| Modes["Ranked groups, each with a decision mode<br/>(take turns, vote, …)"]
        Modes --> State["Beast state<br/>each trait's current value"]
        State --> Overlay["Overlay server (localhost)<br/>/beast (with the vote meter) · /admin"]
        State --> Out["Rules about the beast's state"]
    end
    BotWork -->|"platform events (chat, redeem, cheer, …)"| Adapters
    Out -->|"commands, via the adapter"| BotWork
    Overlay --> OBS["OBS Browser Source"]
```

## Core pipeline

1. **Event in.** An adapter delivers a [standard event](standard-events.md).
2. **Trigger match.** Every configured trigger whose conditions match the event fires.
3. **Behavior.** Each trigger sends a **request** to its group, e.g. "mood = angry for 2 minutes".
4. **Decision.** Each group's **decision mode** turns its live requests into the group's value, and the highest group that has one
   decides the trait's value ([ADR 0054](decisions/0054-triggers-live-in-ranked-groups.md)).
5. **Render and notify.** The overlay gets the new state over a WebSocket. If a state change matches one of the streamer's
   rules, the bot runs the rule's command, through its adapter
   ([ADR 0037](decisions/0037-commands-are-run-by-rules-about-the-beasts-state.md)).

### Traits, groups and decision modes

A **trait** is a piece of the beast's state that chat can influence. The mood is the first; poses and accessories
follow later. Traits change independently of each other.

A trait's triggers live in **groups**, which the streamer names and puts in order
([ADR 0054](decisions/0054-triggers-live-in-ranked-groups.md)). The highest group with something to show decides the trait's value. The
others keep running meanwhile, so their time runs out too, and a lower one shows again if it has time left. Each group has its own
decision mode:

| Mode | How it decides | Status |
|---|---|---|
| **Interrupt** | The newest request shows, and then the one before if it has time left | Built |
| **Replace** | The newest request shows, and the one before is lost | Built |
| **Take turns** | Each request waits until the ones before are done | Built |
| **Vote** | The value with the most live requests wins, one per chatter | Built |
| **Charge meter** | Requests fill a draining bar; when it's full, the value switches for a while | Later |
| **Lottery** | A random pick, with chances in proportion to the requests | Later |

One event can fire several triggers, and all of them count. Inside a group, the higher trigger counts as the newest. The rules for votes
are in [ADR 0014](decisions/0014-priority-levels-and-the-starter-mode-rules.md).

Settings are split: how long a request lasts is set on the trigger that sends it, while the mode's settings (the minimum time a value
stays, a vote's margin) belong to the group. A mode may offer its own display on the overlay, such as the vote meter. Each vote says
when the meter shows, and each trigger whether its votes bring it up. It shows the vote of the group that decides at the moment
([ADR 0029](decisions/0029-the-vote-meter-is-part-of-the-overlay.md)).

A decision mode is an object that keeps its own state
([ADR 0010](decisions/0010-decision-modes-keep-their-own-state.md)). It receives requests and the passage of time, and
reports its value and the data for its display. When the trait's values are edited, it follows the ones that are renamed
and drops the ones that are deleted ([ADR 0026](decisions/0026-decision-modes-follow-edited-values.md)). It also takes on
new settings without losing requests ([ADR 0028](decisions/0028-switching-the-decision-mode-asks-first.md)). The trait around
the groups falls back to the default value when none of them has one. Switching a group's mode starts that group fresh.

The overlay pages are "dumb": they render whatever state they're sent. The admin GUI is served by the same local
process ([ADR 0004](decisions/0004-python-stack.md)). It always shows the live beast in a side panel, with everything
else in tabs next to it ([ADR 0020](decisions/0020-admin-gui-in-tabs-beside-the-live-beast.md)). The events it simulates
act on the real beast, and a "Back to default" button clears all live requests
([ADR 0021](decisions/0021-simulated-events-act-on-the-real-beast.md)). Edits are saved one item at a time and change the
running beast at once, without resetting it ([ADR 0023](decisions/0023-each-item-is-saved-on-its-own.md)).

### Layers and images

The beast's picture is a stack of **layers**, each with a list of rules such as "when the pose is sitting, show
`sitting.png`" ([ADR 0015](decisions/0015-images-chosen-by-layers-with-rules.md)). The most specific matching rule wins, and
a layer without a match shows nothing. A streamer can use a single layer with an image for every combination, or
separate layers for the body, face and accessories. Images can have **attachment points**, so that a face or a hat
follows the body when the pose changes.

The overlay is a transparent page that covers the whole stream, with the beast drawn on it at a size and position from
its config ([ADR 0022](decisions/0022-the-overlay-covers-the-whole-stream.md)). This leaves room for the beast to move
later.

### Config

Each beast has one folder in the user's app data folder, with its traits, layers and triggers in `beast.json` and its
images beside it ([ADR 0016](decisions/0016-config-as-json-in-one-folder-per-beast.md)). On Windows, the folder is
inside the one the streamer chose in the installer ([ADR 0045](decisions/0045-the-installer-asks-where-the-beast-is-saved.md)). App
settings, such as the port, are kept in a separate file, `settings.json`, so they aren't shared with the beast
([ADR 0048](decisions/0048-streamers-can-change-the-port.md),
[ADR 0049](decisions/0049-three-app-settings-to-start-with.md)). The config is checked when the beast starts, and files from older versions are
upgraded after a backup.

### Changing the config format

Every beast and beast pack from an older version has to open in every newer one, and behave as before
([ADR 0060](decisions/0060-every-older-pack-opens-in-every-newer-version.md)). What a change needs:

| Change | What to do |
|---|---|
| A new setting | Make it optional, with `None` as the default that means "as before". Nothing else is needed. |
| A setting is renamed, moved, split or removed | Raise the format version, and convert it in an upgrade function. |
| The same settings now make the beast behave differently | Raise the format version. The upgrade function writes settings that keep the old behavior. |
| A new value that only the streamer can choose | Avoid it: design the feature so that the value is optional. If that's impossible, the upgrade function fills in something neutral that keeps the beast as it was. |

* **Why `None`:** settings that are `None` aren't saved, and all others are, defaults included. Any other default would be in every file
  from then on, and older versions refuse files with settings they don't know.
* **Upgrade functions** are in `config/migrations.py`, one from each format version to the next. They work on the plain JSON data and
  are never deleted. Raising the format version makes older versions refuse all new files, so only do it if a default isn't enough.
* **Old packs in the tests:** `tests/config/old_packs` has backups that released versions really made, and the tests restore them. Never
  change one of them to make a test pass. When a release adds settings, [add a pack](development-setup.md#keeping-a-pack-for-the-tests).

### Beast packs

A pack is a ZIP file with the same content as the beast's folder: `beast.json` and the images it uses
([ADR 0052](decisions/0052-beast-packs-are-zip-files-with-their-own-tab.md)). Opening one checks it, puts its images into the
beast's folder under unused names, and gives the settings that refer to them. Images that are already there are used again.
Nothing else changes until the streamer agrees. Then the current beast is backed up, and the replacement is an ordinary edit, so
Undo works. If the streamer doesn't agree, the new images are deleted.

A pack also has a `made-with.json` with the version of Chat Beast that made it. It's only read if the pack can't be used: if a newer
version made it, the message says to update ([ADR 0059](decisions/0059-packs-say-which-version-made-them.md)).

A pack can come from anyone, so its size is limited, only the images the beast uses are read, and the ids of the bot's commands
are removed. Only the files in the `Backups` folder keep them
([ADR 0051](decisions/0051-backups-keep-the-links-to-commands.md)). Images are served with headers that keep scripts in SVG files
from running.

### Running and timekeeping

The core is plain, synchronous Python that never reads the clock: every call into it includes the current time, and it
returns what changed. A runner outside the core calls it in two cases
([ADR 0009](decisions/0009-synchronous-core-driven-by-a-fixed-tick.md)):

* **when an event arrives**, immediately;
* **on a fixed tick**, 10 times a second, so requests expire on time even when chat is silent.

The runner handles these one at a time, in order. Overlay updates and calls to the bot are sent separately, and only
when something changed, so slow output never holds up the beast. A command that would run more than 5 seconds late, because the
bot is slow to answer, is skipped ([ADR 0043](decisions/0043-commands-that-cant-run-are-skipped-and-shown.md)).

### On Windows

Streamers run an installed program ([ADR 0044](decisions/0044-windows-gets-an-installer.md)): the same one, started by
`installed.py` instead of from a console. It adds a tray icon, a log file in the chosen folder, and messages when it can't
start ([ADR 0046](decisions/0046-on-windows-the-program-is-a-tray-icon.md)). If its port is taken, it offers a free one, since the
admin GUI can't be opened then ([ADR 0048](decisions/0048-streamers-can-change-the-port.md)). The port it's using is in the
registry, for when the program is started a second time.

The installer and the program share three things, which have to stay the same from one version to the next: the registry value
with the chosen folder, the name of the mutex that shows that the program is running, and the installer's id. The uninstaller also
has to know every file that the program saves in the chosen folder.

If the chosen folder is gone, the program first looks in the user's current documents folder, because Windows moves that folder
when OneDrive's backup is turned on.

## Code layout

One package, `src/chat_beast/`, divided into parts with strict rules about what may import what
([ADR 0008](decisions/0008-one-package-with-checked-import-rules.md)):

| Part | Contains | May import from Chat Beast |
|---|---|---|
| `core` | Events, triggers, traits, decision modes, rules, edits, the history of received events | Nothing |
| `config` | Loading, validating and migrating the config file, beast packs, the app settings | `core` |
| `adapters` | Bot-specific code, one module per bot | `core` |
| `server` | Event intake, overlay WebSocket, running the rules' commands, the port | `core` |
| `gui` | Admin GUI | `core` |
| `overlay` | The overlay's HTML, CSS and JavaScript | Not Python |
| `windows.py` | What only Windows can do: tray icon, messages, the chosen folder | Nothing |
| `app.py` | Connects the parts and starts the program from a console | The parts above |
| `installed.py` | Starts the program as installed on Windows | Everything |

`config` and `app.py` also read the program's version number from the package itself. Outside Chat Beast, `core` uses only the standard library and pydantic. The rules are checked by `import-linter` as
part of the tests.

## Guiding principles

The project is meant to evolve: features, approach and scope may change as we learn. These principles keep change
cheap without over-engineering up front.

1. **Small, stable core.** One pipeline: event in → trigger match → request → group's decision mode → beast
   state → overlay render.
   Everything else plugs in around it.
2. **Registries, not a plugin framework.** Trigger types, decision modes and bot adapters are
   each self-contained units registered in a list. Adding a capability means adding a unit, not editing the core. A
   formal third-party plugin system waits until someone needs it.
3. **The config is the contract.** Moods, triggers and settings are user data in a versioned format
   (`"version": 1`). Files from older versions keep working: new settings are optional, and other changes come with an upgrade
   ([above](#changing-the-config-format)).
4. **The core is source-agnostic.** It only sees standard events and never knows which bot sent them
   ([ADR 0002](decisions/0002-source-agnostic-core-fed-by-standard-events.md)).
5. **The core is GUI-agnostic.** It doesn't import the GUI framework, so the GUI can be replaced without
   touching it.
6. **Vertical slices.** Build each feature thin and end to end (one redeem → one request → the image changes on
   stream) before widening any layer.
7. **Testable without a stream.** A simulate panel and plain HTTP endpoints let any event be faked, so
   development needs no live stream, Windows machine or running bot.
8. **Local endpoints bind to localhost only.** Neither our event intake nor Mix It Up's Developer API
   authenticates callers. Ours also refuse requests that a browser sends on behalf of another website
   ([ADR 0012](decisions/0012-refuse-requests-from-other-websites.md)).
