# 0044. Windows gets an installer

**Status:** Accepted (2026-12-26).

## Context

Streamers need to run Chat Beast on Windows without installing Python, and to update it easily. PyInstaller builds the Windows
version ([ADR 0004](0004-python-stack.md)), either as a folder or as a single exe. ADR 0004 chose a folder, but not how
streamers get it.

Trial builds of both worked. The folder took 69 MB in about 750 files and started in about 1 second. The single exe took 34 MB
and started in about 2 seconds.

## Decision

1. **Streamers download an installer**, a single file that puts the folder build in place, adds Chat Beast to the Start menu,
   and lets it be uninstalled in Windows' settings.
2. **Updating is downloading and running the newer installer.** It replaces the program and keeps the beast.
3. **The beast is never saved in the program's folder**, so that neither updating nor uninstalling deletes it.

Rejected:

* **A single exe that runs without being installed:** the simplest download, but it unpacks itself into a temporary folder at
  every start. That makes false antivirus alarms more likely, and leaves the unpacked copy behind if the program is killed.
  Shortcuts break when a newer exe has another name or place.
* **The folder as a zip file:** nothing to install, but the exe only works beside its hundreds of files, and updating means
  replacing the folder by hand.

## Consequences

* Installing, updating and uninstalling work as they do for most Windows programs.
* There's an installer script to maintain, and the installer has to be built and tested on Windows.
* Without code signing, Windows can still warn about an unknown publisher, and false antivirus alarms are less likely but not
  ruled out.
