# 0013. Test every behavior, mostly with fast tests

**Status:** Accepted (2026-12-19).

## Context

The core is synchronous and is given the time ([ADR 0009](0009-synchronous-core-driven-by-a-fixed-tick.md)), so most
behavior can be tested quickly, without waiting or running a server. The parts around it (intake, runner, overlay) can
still break where they meet. Streamers' setups involve OBS, Mix It Up and Windows, none of which should be needed to
develop Chat Beast.

## Decision

1. **Kinds of tests:**

   | Kind | What it checks | Amount |
   |---|---|---|
   | Core | Triggers, traits and decision modes, with the time passed in | Most tests |
   | Shared mode test | Every decision mode's value returns to `None` after requests stop ([ADR 0010](0010-decision-modes-keep-their-own-state.md)) | One, run for each mode |
   | Server | Accepted and rejected events, refused websites, WebSocket messages | Some |
   | Runner | Requests expire when no events arrive | A few |
   | Browser | An event from the dummy bot shows the correct image in Chromium (Playwright) | Very few, as they're the slowest |
   | Import rules | `import-linter` ([ADR 0008](0008-one-package-with-checked-import-rules.md)) | One |

2. **New behavior comes with tests**, in the same commit.
3. **A bug fix starts with a test that fails** because of the bug.
4. **All tests pass before a commit**, along with `ruff` and `mypy`. The browser tests can be skipped while working, but
   not before committing.
5. **Tests never need the internet, a real bot or Windows.**
6. **Tests wait for a result, not a fixed time**, so they stay fast and reliable.

Rejected:

* **Testing only the core:** the least work, but it misses breakage between the parts.
* **A required coverage percentage:** hard to skip tests, but it encourages tests that raise the number without checking
  much.

## Consequences

* OBS and Mix It Up are checked by hand.
* Nothing enforces the rules automatically until the project is hosted on GitHub, where the tests can run on every push.
