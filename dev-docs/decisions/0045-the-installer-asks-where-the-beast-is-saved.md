# 0045. The installer asks where the beast is saved

**Status:** Accepted (2026-12-26). Amends the location in [ADR 0016](0016-config-as-json-in-one-folder-per-beast.md).
Amended by [ADR 0053](0053-the-installer-recognizes-an-installed-version.md).

## Context

ADR 0016 saves the beast in the user's app data folder, which is hidden on Windows. Streamers put work into their beast, so they
should choose where it's saved, and find it again for a backup. It's never in the program's own folder
([ADR 0044](0044-windows-gets-an-installer.md)).

## Decision

1. **The installer asks for the folder.** It suggests `Chat Beast` in the user's documents, and later versions suggest the
   folder chosen before.
2. **An existing beast is kept.** If the chosen folder already has one, Chat Beast uses it. Otherwise, it starts with a copy of the
   sample.
3. **If the folder is gone, Chat Beast says so** instead of starting with a new beast. Running the installer again points it to
   another place.
4. **The Setup tab shows the folder**, with a button that opens it.
5. **Uninstalling keeps the beast, unless the streamer asks for it to be deleted.** The uninstaller offers that, turned off at
   first.
6. **Only what Chat Beast saved is deleted.** Its files are in a folder of their own inside the chosen one, so that choosing a
   folder with other files in it is safe.

When Chat Beast runs from source, the beast stays in the app data folder.

Rejected:

* **The program asks on its first start:** another question right after the installer's, and a page for choosing folders would
  have to be built.
* **A fixed folder:** simplest, but the streamer can't choose, such as to use another drive.

## Consequences

* Uninstalling and reinstalling brings the beast back.
* The installer passes the folder to the program, which has to work the same from one version to the next.
* A streamer who moves the folder has to run the installer again.
