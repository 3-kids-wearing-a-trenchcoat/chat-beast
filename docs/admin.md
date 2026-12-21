# Watching and testing your beast

> [!NOTE]
> **Implemented.** Everything on this page works. Editing your beast in the admin page will follow.

While Chat Beast is running, open <http://localhost:8420/admin> in your browser. The admin page shows what your beast is
doing, and lets you test it without a stream.

## The live beast

The side panel shows a close-up of your beast as it is on stream, with its [current mood](glossary.md) below. Switch on
**Show the whole screen** to see where on your stream it stands. The checkerboard marks the parts where your stream shows
through. In a narrow window, the panel moves to the top.

**Back to default** clears all requests and overrides at once, so the beast returns to its default mood. Use it after
testing, or during a stream when the beast is in a mood you don't want. Chat can change the mood again right away.

## Simulating events

Under **Simulate**, each of your triggers has a button that sends an event it reacts to, such as a raid or a redeem. A
trigger for emotes has a button for each emote. The text next to a button says what the trigger does.

> [!WARNING]
> Test events act on the real beast, so they also show on stream. When your beast uses the vote mode, every click counts
> as a vote.

## Recently received events

This list shows the newest events, from your stream bot and from the buttons, and which triggers they fired. Events you
simulated are marked **Test**.

It helps when the beast doesn't react as you expect:

* **The event isn't listed:** it didn't reach Chat Beast, so check the setup in your stream bot.
* **"Rejected":** it arrived, but something in it was missing or wrong. The reason is given.
* **"No trigger fired":** it arrived, but none of your triggers match it. Compare its name or amount with your trigger.
* **Another trigger is listed than you expected:** when an event fires several triggers, only the one that counts is
  shown (see [Rank](glossary.md)).

Chat messages that fire no trigger are hidden, since a busy chat would fill the list. Switch on **Show chat messages
that fire no trigger** to see them.
