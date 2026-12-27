# 0053. The installer recognizes an installed version

**Status:** Accepted (2026-12-27). Amends [ADR 0045](0045-the-installer-asks-where-the-beast-is-saved.md).

## Context

Updating means running the newer installer ([ADR 0044](0044-windows-gets-an-installer.md)). It went through the same pages as the
first time and asked again where to save the beast. That looks like a second installation: streamers could worry about their
beast, or choose another folder by accident and start with a sample beast.

## Decision

1. **If Chat Beast is already installed, the first page says so,** with the installed version, and offers three choices:
   * **Update** (selected at first). It's called *Reinstall* for the same version and *Go back* for an older one.
   * **The same, and change where the beast is saved.**
   * **Uninstall.** This starts the normal uninstaller, which asks first, and closes the installer.
2. **Updating asks nothing else.** The folder and the desktop shortcut stay as chosen before.
3. **Going back to an older version is allowed, with a warning** that it may not be able to open the beast.
4. **If the beast's folder is gone, the installer says so** and asks for its new place.
5. **It asks before leaving a beast behind.** Choosing a folder without a beast doesn't move the old one, so Chat Beast would
   start there with a sample. The default answer is No.

Rejected:

* **Going through the usual pages again,** which is what most installers made with Inno Setup do: it doesn't say that the beast is
  kept.
* **Updating without any page:** quickest, but it hides which version is installed, and leaves no place for the other choices.

## Consequences

* The installer relies on what Inno Setup saves in the registry about the installed version.
* Streamers still have to move the beast's folder themselves.
