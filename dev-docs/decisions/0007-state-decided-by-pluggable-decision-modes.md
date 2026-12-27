# 0007. State is decided by pluggable decision modes

**Status:** Accepted (2026-12-17). Amends [ADR 0001](0001-run-alongside-an-existing-stream-bot.md): voting and
forced moods become one decision mode and overrides. Amended by [ADR 0014](0014-priority-levels-and-the-starter-mode-rules.md): requests carry a
priority level instead of a weight.
Also amended by [ADR 0054](0054-triggers-live-in-ranked-groups.md): each group of triggers has its own decision mode.

## Context

The first design had a single way of turning chat's input into the beast's mood: a weighted vote, with votes that
expire, and "forced moods" for big moments. Voting suits a general mood, but other parts of the beast suit other
rules. A "!sleep" command should just put the beast to sleep, and "enough angry emotes in a minute" is a threshold,
not a majority.

Two things were tangled: **what chat asks for** (a redeem, an emote or a cheer asking for "angry") and **how those
requests become what the beast shows**.

Two places to attach the rule were considered:

* **A decision mode per trait** (a trait is a piece of the beast's state, such as its mood), with overrides cutting
  across any mode for big moments.
* **A mode per trigger**: each trigger says whether its request is instant or a vote. This is more flexible, but
  mixing modes on one trait is unclear: when an instant request lands during a vote, how long does it last, and
  what happens to the votes? Answering that means inventing priority and duration rules.

## Decision

1. **Triggers send requests, not votes.** A request asks for a value of a trait (e.g. mood = angry) and carries the
   requester, a weight and a lifetime, all set on the trigger.
2. **Each trait has exactly one decision mode**, chosen and configured by the streamer, which turns the trait's live
   requests into its current value. Mode-specific settings, such as the vote mode's hysteresis or the instant mode's
   minimum hold time, belong to the mode.
3. **Overrides cut across every mode:** a trigger can set a trait's value for a set time regardless of its mode.
   They replace forced moods.
4. **Decision modes are a registry**, like trigger types and adapters: each mode is a self-contained unit behind one
   interface, so new modes can be added without touching the core.
5. **A mode may offer its own display**, as an optional overlay: the vote mode's is the vote meter.
6. **The starter set has two modes: instant and vote.** Further modes are expected; the ones identified so far are
   listed in the [roadmap](../roadmap.md#later): charge meter, queue and lottery.

Rejected:

* **A mode per trigger:** mixing modes on one trait needs priority and duration rules that overrides already cover
  more simply.
* **Voting as the only mechanism:** it fits a general mood, but not commands, thresholds or turn-taking.

## Consequences

* The pipeline gains a step: event → trigger → request → the trait's decision mode → state → overlay
  ([Architecture](../architecture.md#core-pipeline)).
* The open questions about voting are scoped to the vote mode.
* The decision mode interface (what a mode receives, what it reports, what its display gets) must be specified
  before implementation.
* Traits other than the mood, such as accessories, fit the same model when they're added.
* "Vote" and "forced mood" are no longer core concepts: a vote is a request under the vote mode, and a forced mood
  is an override.
