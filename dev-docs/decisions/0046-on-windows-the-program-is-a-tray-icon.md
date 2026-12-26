# 0046. On Windows, the program is a tray icon

**Status:** Accepted (2026-12-26). Amended by [ADR 0049](0049-three-app-settings-to-start-with.md): opening the admin GUI at the
start can be turned off.

## Context

The admin GUI and the overlay open in a browser and in OBS, so the program itself needs no window. Streamers still need to see
that it's running, and a way to quit. From source, it runs in a console and stops with Ctrl+C.

## Decision

1. **The installed program shows an icon in the system tray**, with "Open" and "Quit" in its menu. There's no console window.
2. **Starting it opens the admin GUI in the browser.** Starting it again while it's running does only that.
3. **The admin GUI can quit the program too**, after a confirmation.
4. **If it can't start, a Windows message says why**, such as when the beast's folder is gone.
5. **It writes a log file**, kept with the saved data.

Rejected:

* **A window with the admin GUI inside:** looks the most like a normal program, but closing it by habit could stop the beast
  mid-stream unless there's a tray icon as well, and it adds a larger component. It can still be added later.
* **A console window:** nothing to build, but it looks technical, and closing it stops the beast.

## Consequences

* Closing the browser tab doesn't stop the beast.
* Windows 11 often hides tray icons. The Start menu entry and the button in the admin GUI work without finding the icon.
* The tray icon and the messages have to be tested on Windows.
