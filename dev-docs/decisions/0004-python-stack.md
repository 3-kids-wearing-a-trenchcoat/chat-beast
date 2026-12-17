# 0004. Python stack: FastAPI, pydantic, NiceGUI and a plain HTML/JS overlay

**Status:** Accepted (2026-12-17).

## Context

The developer is most comfortable with Python. Since Chat Beast doesn't talk to Twitch directly
([ADR 0001](0001-run-alongside-an-existing-stream-bot.md)), the main reason to consider TypeScript is gone: its
strong Twitch library, Twurple, isn't needed. The integrations are plain HTTP and, later, a WebSocket client, which
Python handles well.

One part can't be Python: OBS's Browser Source is an embedded Chromium browser, so the overlay must be HTML, CSS and
JavaScript.

The admin GUI is mostly forms (moods, triggers, image uploads, a simulate panel) and a live preview of the overlay.
The options considered were:

| | NiceGUI | FastAPI + Jinja + htmx | PySide6 (Qt) |
|---|---|---|---|
| Language | All Python | Python, HTML templates and CSS | All Python |
| Ready-made form, upload, table and dialog components | Yes | Written by hand | Yes |
| Shares one server with the overlay | Yes (it runs on FastAPI) | Yes | No |
| Live overlay preview | Easy (iframe) | Easy (iframe) | Needs QtWebEngine |
| Lock-in | Moderate | Low | Moderate |

## Decision

1. **Python 3.13.**
2. **FastAPI on uvicorn** serves everything from one local process: the event intake, the overlay pages and their
   WebSocket state stream, and the admin GUI.
3. **pydantic v2** models the standard events and the versioned config, and validates them.
4. **NiceGUI for the admin GUI**, mounted on the same FastAPI app. The core doesn't import NiceGUI, so the GUI can be
   replaced without touching it.
5. **The overlay is a plain HTML page with a little JavaScript**: no framework, no npm and no build step. It
   receives state over a WebSocket and swaps images.
6. Other runtime libraries: **httpx** for calls to bots' APIs, **platformdirs** for where config and images live
   on each OS, **Pillow** for checking uploaded images; later **websockets** (Streamer.bot) and **pystray** (tray
   icon).
7. Development tools: **pytest**, **ruff** for linting and formatting, **mypy** for type checking, and
   **Playwright** with Chromium for headless checks and screenshots of the overlay and the GUI.
8. **PyInstaller builds the Windows executable, on Windows** (a VM or a CI runner), as a folder rather than a
   single file.

Each library is added to `environment.yml` when the code first needs it.

Rejected:

* **TypeScript end to end:** one language for overlay and backend, but its main advantage (Twurple) no longer
  applies, and it's not the developer's preferred language.
* **FastAPI + Jinja + htmx for the GUI:** lighter and standards-based, but every form is hand-written HTML. It
  remains the fallback if NiceGUI proves limiting.
* **PySide6:** a second UI technology beside the web overlay, heavy to embed the preview, and large binaries.

## Consequences

* Almost everything is Python; the overlay's JavaScript is small and self-contained.
* PyInstaller can't cross-compile, so release builds need Windows.
* PyInstaller executables can trigger antivirus false positives; a folder build reduces this.
* NiceGUI is opinionated and changes often; keeping the core independent of it limits the cost of replacing it.
