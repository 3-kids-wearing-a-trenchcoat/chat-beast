# 0014. Priority levels replace weights, and the rules of the starter modes

**Status:** Accepted (2026-12-19). Amends [ADR 0007](0007-state-decided-by-pluggable-decision-modes.md): requests carry
a priority level instead of a weight.
Amended by [ADR 0054](0054-triggers-live-in-ranked-groups.md): priority levels and overrides are replaced by groups, and the instant
mode is called *Interrupt*.

## Context

In ADR 0007, each request carries a weight, so that a redeem can count more than an emote. That raised the question of
what happens when one chatter sends both: if the newest request replaces the old one, a stray emote wipes out a paid
redeem; if they add up, spammers win. Weights are also hard to choose: nobody knows whether a redeem is worth 5 emotes
or 50. What streamers usually mean is simpler: redeems beat emotes.

The exact rules of the instant and vote modes were also still open.

## Decision

**Priority levels**

1. **Each trigger has a priority level** for the requests it sends. By default, chat is low and everything else (redeems,
   Bits, subs, …) is high. The streamer can change this, or put everything on one level.
2. **Only the highest level with live requests counts**, in every decision mode.
3. **Lower levels are still collected and expire as usual.** When the higher level runs out, the trait goes straight to
   what the lower level is asking for at that moment.

**Requests from chat**

4. **In a message, only the last emote linked to a value counts.** A message without one leaves the chatter's earlier
   request alone.

**Vote mode**

5. **Each chatter has one vote per level**, and their newest replaces the old one. Repeating a request restarts its
   lifetime. Every vote counts the same.
6. **Requests without a known sender each count separately.**
7. **The value with the most votes wins.** To replace the current value, a challenger must lead it by a margin, 10% by
   default. In a tie, the current value stays; if there's none to keep, the most recently requested of the tied values
   wins.

**Instant mode**

8. **The newest live request wins.** When it expires, the previous one resumes if it's still live.

**Both modes**

9. **A value stays for a minimum time**, 3 seconds by default, even if its request expires sooner. Requests made
   meanwhile are considered when it ends, if they're still live.
10. **The minimum time doesn't apply to the default value, or to a request from a higher level**, which takes over
    immediately.

Rejected:

* **Weights:** flexible, but a number every streamer would have to guess, with no good answer for one chatter sending
  both strong and weak requests.
* **Ignoring lower levels completely while a higher one is active:** the beast would drop to its default when the higher
  level ends, although chat is still asking for something.

## Consequences

* One redeem silences everyone's emotes for that trait until it expires. Streamers can shorten its lifetime or put both
  on the same level.
* A large cheer counts the same as a small one. A trigger can still treat them differently through its conditions.
* The shared helper from [ADR 0010](0010-decision-modes-keep-their-own-state.md) also finds the highest live level, so
  modes don't each implement it.
* The last emote only means something if the bot lists emotes in message order, which needs checking for Mix It Up.
* Every request has a lifetime for now. Requests that last until changed are planned for traits such as a pose.
