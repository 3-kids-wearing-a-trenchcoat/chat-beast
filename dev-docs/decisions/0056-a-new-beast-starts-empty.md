# 0056. A new beast starts empty

**Status:** Accepted (2026-12-27).

## Context

A fresh installation starts with a sample beast, so that there's something to see and try. A streamer who wants to make their own beast
from nothing had to delete everything in it first.

## Decision

1. **The Backup & share tab has a "Start a new beast" button.** The new beast replaces the current one in the same way as an imported one:
   Chat Beast shows it and asks first, the current beast is backed up, and Undo brings it back
   ([ADR 0050](0050-importing-a-beast-pack-replaces-the-beast.md)).
2. **The new beast is empty:** no groups, no triggers and no commands. It has one mood, "neutral", since a beast can't be without one. Its
   image is the sample's, until the streamer chooses their own.
3. **A fresh installation still starts with the sample beast.**

Rejected:

* **Starting a new beast from the sample:** it would already do things that the streamer didn't choose.
* **Asking for the first image right away:** one more step before there's anything to see, and the Moods tab already does this.

## Consequences

* The sample beast doesn't come back this way. If it wasn't changed, the backup has it.
