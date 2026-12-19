# 0008. One package with checked import rules

**Status:** Accepted (2026-12-19).

## Context

The core must stay independent of the bots ([ADR 0002](0002-source-agnostic-core-fed-by-standard-events.md)) and of
the GUI framework ([ADR 0004](0004-python-stack.md)). Nothing in Python enforces that by itself: one convenient
import is enough to tie the core to NiceGUI or Mix It Up, and it can happen indirectly, through another module.

The options considered were one package divided into subpackages with checked import rules, several separately
installed packages, and flat modules without rules.

## Decision

1. **One package, `chat_beast`, in a `src/` folder**, divided into subpackages:
   ```
   src/chat_beast/
     core/        events, triggers, traits, decision modes
     config/      loads, validates and migrates the config file
     adapters/    one module per bot: dummy first, then Mix It Up
     server/      event intake, overlay WebSocket
     overlay/     HTML, CSS and JavaScript
     gui/         admin GUI (later)
     app.py       connects everything and starts it
   tools/         development tools, such as the dummy bot's command-line script
   tests/
   ```
2. **Import rules:**
    1. `core` imports only the standard library and pydantic, and nothing from the rest of Chat Beast.
    2. `config`, `adapters`, `server` and `gui` may import `core`, but not each other.
    3. Only `app.py` knows about all the parts and connects them.
    4. Bot-specific code lives only in `adapters`.
    5. The dummy bot's script imports nothing from Chat Beast. It only sends HTTP, like a real bot.
3. **`import-linter` checks the rules as part of the tests.** It also catches indirect imports.

Rejected:

* **Separate packages:** the strongest boundaries, but several packages to install and keep in step is too heavy for
  one developer and one app.
* **Flat modules without rules:** the fastest start, but the core would get tangled with everything else over time.
* **A homemade import test:** avoids a dependency, but we'd have to write and maintain the logic for indirect imports
  ourselves.

## Consequences

* Parts that need each other at run time are connected in `app.py`. For example, the GUI saves the config through
  something `app.py` hands it, not by importing `config`.
* Import rules can't fully check that bot-specific code stays in `adapters`, so that also relies on review.
* The `src/` folder means installing the package once during setup (`pip install -e .`). In return, tests run against
  the installed package, which catches packaging mistakes earlier.
* `import-linter` is added to `environment.yml`, from conda-forge, when the first code is written.
