# 0009. A synchronous core driven by a fixed tick

**Status:** Accepted (2026-12-19).

## Context

Requests expire, so a trait's value sometimes has to change when no event arrives. Checking expiry only when an event
comes in isn't enough: in a quiet chat, the beast would stay stuck in a mood that should have ended. Something has to
make these changes happen on time, and tests must be able to check them without waiting.

The options considered were timers set by the core itself, a core that reports when its next change is due so that a
runner can wake it then, and a fixed tick.

A fixed tick costs little. In a quick measurement with a simplified vote tally (Python 3.13, Ryzen 7 5800X3D), 10 ticks
a second used 0.08% of one CPU core with no live requests, 0.18% with 1,000 and 1.0% with 10,000. Expiry was noticed
51 ms late on average and 98 ms at worst.

## Decision

1. **The core is plain, synchronous Python.** It never reads the clock, sleeps or starts timers. Every call into it
   includes the current time, and it returns what changed.
2. **A runner outside the core calls it 10 times a second**, whether or not anything happened, so expired requests are
   always noticed.
3. **Events don't wait for a tick.** The runner passes them to the core as they arrive. It handles events and ticks one
   at a time, in order, so two can't change the state at once.
4. **Everything runs in one process on one asyncio loop.** The intake checks an event, queues it and replies
   immediately.
5. **Slow output never blocks the runner.** Overlay updates and calls to the bot are sent separately, and only when
   something changed.
6. **Time comes from a monotonic clock**, so changing the computer's clock can't expire requests early or late.
7. **Decision modes use elapsed time and never count ticks**, so a delayed tick doesn't change the result.

Rejected:

* **Timers in the core:** exactly on time, but scattered through the core, and tests would have to wait or fake the
  event loop.
* **A core that reports when its next change is due:** exact, and does nothing while idle, but every decision mode must
  get that time right, and a mistake leaves the beast stuck in a mood. Neither benefit would be noticeable.

## Consequences

* Expiry is up to about 0.1 seconds late, which viewers won't notice.
* Decision modes don't have to work out when their next change is due, which keeps new modes simple.
* Tests pass in whatever time they need, so checking a 30-second expiry takes no waiting.
* The runner needs its own test that requests expire when no events arrive.
