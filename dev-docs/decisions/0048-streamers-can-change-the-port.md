# 0048. Streamers can change the port

**Status:** Accepted (2026-12-26).

## Context

Chat Beast uses port 8420, and only a command-line option changes it, which the installed program doesn't offer to streamers. If
another program uses the port, Chat Beast can't start.

Two things make changing it tricky. The admin GUI uses the port too, so it can't be opened while the port is taken. And the port
is part of the addresses in OBS and in every event connected in Mix It Up, so these stop working when it changes.

## Decision

1. **If the port is taken, Chat Beast asks** whether to use a free one from now on, and says that the addresses in OBS and Mix It
   Up then have to be updated.
    * **Yes** saves the new port, starts Chat Beast and opens the Setup tab.
    * **No** closes Chat Beast and changes nothing.
2. **The Setup tab has a field for the port.** A change takes effect the next time Chat Beast starts.
3. **After a change, the Setup tab lists what to update** in OBS and Mix It Up.
4. **The port is saved in the app settings file**, apart from the beast
   ([ADR 0016](0016-config-as-json-in-one-folder-per-beast.md)), in the folder that the streamer chose. Updates keep it, and beast
   packs don't include it.

When Chat Beast runs from source, the command-line option still sets the port.

Rejected:

* **Only a field in the Setup tab:** it can't be reached while the port is taken, which is when it's needed most.
* **Using a free port without asking:** Chat Beast always starts, but OBS and Mix It Up stop working, and the streamer doesn't
  know why.

## Consequences

* A program that only uses the port now and then doesn't force a change: the streamer can answer "No" and close it.
* Starting Chat Beast again while it's running opens the admin GUI, so it has to know the port that's in use.
* The uninstaller's option to delete the beast has to delete the settings file too.
