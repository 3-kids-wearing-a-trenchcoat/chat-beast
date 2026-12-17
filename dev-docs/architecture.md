# Architecture

> [!WARNING]
> **Not yet implemented.** This describes the planned design.

Chat Beast is an on-stream mascot whose state is controlled collectively by a streamer's chat. It runs
**alongside** the streamer's existing automation bot (Mix It Up, Streamer.bot, …) and implements only what those
bots don't: the character itself ([ADR 0001](decisions/0001-run-alongside-an-existing-stream-bot.md)).

It isn't tied to one character or kind of stream: any streamer defines their own character, its moods, and what chat
does to it.

## Goals

* A character overlay in OBS (Browser Source) whose state chat drives through redeems, Bits, subs, raids,
  donations and the content of chat messages, including emotes.
* Everything is streamer-defined: moods, images, triggers, weights. Nothing is pre-baked.
* Live next to existing stream bots instead of replacing them.
* Easy setup: run one executable, paste a few URLs into the bot, add a Browser Source.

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
| Moods, images, voting, forced moods | Beast |
| Mapping events to beast behaviors | Beast |
| Rendering the character (OBS Browser Source) | Beast |
| Reacting to beast state changes (e.g. a scene change when the beast gets angry) | Bot, triggered by beast events |

## Overview

```mermaid
flowchart TB
    subgraph Bot["Stream bot (Mix It Up first)"]
        BotWork["Platforms, donations, OBS,<br/>avatar software, hotkeys, refunds"]
    end
    subgraph Beast["Chat Beast"]
        Adapters["Adapters (one per bot)"] -->|standard events| Triggers["Trigger matching"]
        Triggers --> Behaviors["Behaviors"]
        Behaviors --> State["Beast state<br/>votes, forced moods, current mood"]
        State --> Overlay["Overlay server (localhost)<br/>/beast · /vote-meter · /admin"]
        State --> Out["Beast events"]
    end
    BotWork -->|"platform events (chat, redeem, cheer, …)"| Adapters
    Out -->|"via the adapter (e.g. mood changed)"| BotWork
    Overlay --> OBS["OBS Browser Sources"]
```

## Core pipeline

1. **Event in.** An adapter delivers a [standard event](standard-events.md).
2. **Trigger match.** Every configured trigger whose conditions match the event fires.
3. **Behavior.** Each fired trigger runs its behaviors, e.g. "vote for mood X with weight W for T seconds" or
   "force mood Y for T seconds".
4. **Beast state.** Votes, forced moods and the resulting current mood are updated.
5. **Render and notify.** The overlay gets the new state over a WebSocket, and a state change emits a beast
   event to the bot through its adapter.

The overlay pages are "dumb": they render whatever state they're sent. The admin GUI is served by the same local
process ([ADR 0004](decisions/0004-python-stack.md)).

## Guiding principles

The project is meant to evolve: features, approach and scope may change as we learn. These principles keep change
cheap without over-engineering up front.

1. **Small, stable core.** One pipeline: event in → trigger match → behavior → beast state → overlay render.
   Everything else plugs in around it.
2. **Registries, not a plugin framework.** Trigger types, behavior types and bot adapters are each
   self-contained units registered in a list. Adding a capability means adding a unit, not editing the core. A
   formal third-party plugin system waits until someone needs it.
3. **The config is the contract.** Moods, triggers and settings are user data in a versioned format
   (`"version": 1`). Changing how something works means writing a migration, not breaking setups.
4. **The core is source-agnostic.** It only sees standard events and never knows which bot sent them
   ([ADR 0002](decisions/0002-source-agnostic-core-fed-by-standard-events.md)).
5. **The core is GUI-agnostic.** It doesn't import the GUI framework, so the GUI can be replaced without
   touching it.
6. **Vertical slices.** Build each feature thin and end to end (one redeem → one vote → the image changes on
   stream) before widening any layer.
7. **Testable without a stream.** A simulate panel and plain HTTP endpoints let any event be faked, so
   development needs no live stream, Windows machine or running bot.
8. **Local endpoints bind to localhost only.** Neither our event intake nor Mix It Up's Developer API
   authenticates callers.
