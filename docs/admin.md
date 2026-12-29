# The admin page

> [!NOTE]
> **Implemented.** Everything on this page works.

Click Chat Beast's [icon next to the clock](install.md#starting-and-quitting), or open <http://localhost:8420/admin> in your
browser while it's running. The admin page shows what your beast is
doing, and lets you test it and change it.

## The live beast

The side panel shows a close-up of your beast as it is on stream, with its [current mood](glossary.md) below. Switch on
**Show the whole screen** to see where on your stream it stands. The checkerboard marks the parts where your stream shows
through. In a narrow window, the panel moves to the top.

**Back to default** clears everything that's active or still waiting for its turn, so the beast returns to its default mood. Use it after
testing, or during a stream when the beast is in a mood you don't want. Chat can change the mood again right away.

**Undo** takes back your last change to the beast, which is named below it.

> [!NOTE]
> What you change here is saved right away and also shows on stream. Requests from chat aren't lost when you do,
> unless you delete their mood or group, or change [how the group decides](#how-a-group-decides).

## Testing: the Live tab

### Simulating events

Under **Simulate**, each of your triggers has a button that sends an event it reacts to, such as a raid or a redeem. A
trigger for emotes or words has a button for each of them. The text next to a button says what the trigger does. The triggers are listed
under their [groups](#what-chat-can-do-the-triggers-tab).

> [!WARNING]
> Test events act on the real beast, so they also show on stream. In a group with a vote, every click counts as a
> vote.

### Recently received events

This list shows the newest events, from your stream bot and from the buttons, and which triggers they fired. Events you
simulated are marked **Test**.

It helps when the beast doesn't react as you expect:

* **The event isn't listed:** it didn't reach Chat Beast, so check that it's
  [connected in Mix It Up](mix-it-up.md#check-that-it-works).
* **"Rejected":** it arrived, but something in it was missing or wrong. The reason is given.
* **"No trigger fired":** it arrived, but none of your triggers match it. Compare its name or amount with your trigger.
* **A trigger is listed, but the beast shows another mood:** a higher group may be showing something, or the trigger's own group has
  chosen another request. See [what beats what](#what-beats-what).

Chat messages that fire no trigger are hidden, since a busy chat would fill the list. Switch on **Show chat messages
that fire no trigger** to see them.

## Moods and images: the Moods tab

Click a mood to change it, or **Add mood** for a new one. A mood needs a name and an image:

* **Image:** PNG, GIF, WebP, JPEG or SVG, including animated ones, of at most 50 MB. Use one with a transparent
  background, so that your stream shows around the beast. Chat Beast makes its own copy.
* **Name:** when you rename a mood, everything that uses it is updated too.
* **Default mood:** the mood the beast shows when nothing else is active.

To delete a mood, open it and click **Delete**. If triggers or commands use it, you choose whether to switch them to another
mood or delete them too. The default mood can't be deleted until you make another one the default.

## What chat can do: the Triggers tab

A [trigger](glossary.md) says what happens to the beast when something happens on your stream. Triggers are in groups, which you
name yourself. The sample beast has three: "Thanks", "Redeems" and "Emotes".

### What beats what

**A higher group always beats a lower one.** With "Thanks" at the top, a raid surprises the beast even while chat votes with emotes.
When the higher group is done, the lower one shows again if it has time left. Time also runs while a group isn't showing.

To change the order, drag a group by its handle, or select the handle and use the up and down arrow keys.

### How a group decides

Click a group's name to change it, or **Add group** for a new one. Choose what happens when something new arrives while
another one is active:

* **Interrupt:** the new one shows at once. Then the earlier one shows again, if it has time left.
* **Replace:** the new one shows at once, and the earlier one is lost.
* **Take turns:** the new one waits until the earlier ones are done. This suits short moods, such as a reaction to each donation.
  There's no limit to how many can wait.
* **Vote:** the mood with the most votes shows. Each chatter has one vote, and a new one replaces their old one.

These settings make a group calmer:

* **Keep each mood for at least:** stops the beast from switching moods too fast. A higher group doesn't wait for it. *Take turns*
  doesn't have this setting.
* **Lead needed to replace the current mood** (only for a vote): how many more votes another mood needs. With 10%, a mood with
  20 votes is replaced once another has 22. A higher number makes the mood steadier.

> [!WARNING]
> When you change how a group decides, it forgets everything chat has asked for so far, including redeems that are still active.
> Undo can't bring that back, so Chat Beast asks first. The other groups keep their requests, and changing only the name or the
> numbers keeps everything.

To delete a group, open it and click **Delete**. If it has triggers, you choose whether to move them to another group or delete them too.

### Adding and changing triggers

Click a trigger to change it, or **Add trigger** for a new one. Choose what sets it off, the mood, how long it lasts, and its group. In
the form of a trigger, you can also duplicate or delete it. **Undo** brings a deleted trigger back.

For cheers and raids, you can set a minimum, a maximum or both. Leave them empty so that every one counts. This way, "Cheer
of 1 to 999 Bits" can be in one group and "Cheer of 1,000+ Bits" in a higher one. Donations all count the same, whatever their amount.

**Emotes or words are used in chat** reacts to emotes, including those of BetterTTV, FrankerFaceZ and 7TV, and just as well to ordinary
words. If a message has several from your list, the last one counts. Phrases with a space aren't possible.

* **For emotes,** type each name exactly as it's written in chat, including capital letters.
* **For words,** switch on **Ignore capital letters and punctuation**. Then "Happy" and "HAPPY!!" both count as "happy", but "unhappy"
  doesn't. The switch applies to the whole trigger, so put emotes that need their exact spelling in another one.

> [!TIP]
> The beast doesn't understand what a message means: "not happy" also counts as "happy". A keyword that nobody types by accident, such as
> "!happy", avoids that.

Drag a trigger by its handle to move it, also into another group. The up and down arrow keys work here too.

### When one event sets off several triggers

All of them count, each in its own group. If they're in the same group, the higher one goes first:

* **Interrupt:** the higher one shows, and then the lower one if it has time left.
* **Replace:** only the higher one shows.
* **Take turns:** both show, the higher one first.
* **Vote:** the vote goes to the mood of the higher one.

### Warnings

* **"This never counts":** a higher trigger in the same group reacts to the same events, so it always beats this one. Move the more
  specific one up: "Cheer of 1,000+ Bits" belongs above "Any cheer".
* **"Any single chatter can set this off":** you put emotes or words in a group above a vote. One chatter can then change the mood, even while
  the others are voting.

### The vote meter

If a group votes, a [vote meter](glossary.md) on your stream can show chat how the vote stands. It has a bar for each of
the five moods with the most votes, and a yellow border marks the mood the beast shows now. That isn't always the top
one, because another mood needs a lead to replace it. In the group's form, choose when the meter shows:

* **Never.**
* **When there are votes:** set how many it takes for the meter to appear. It stays until those votes have run out.
* **Always.**

The meter hides while a higher group shows.

You can also choose which votes make it appear. Open a trigger and switch off **Its votes make the vote meter appear**. If you
do that for emotes, for example, the meter only appears once someone votes in another way, such as with a redeem in the same group. Once
it's there, it shows all votes of the group.

## What the beast can do: the Commands tab

Your beast can run a command in Mix It Up when its mood changes. The command can do anything Mix It Up can: switch a scene,
play a sound, post in chat, change your lights. This is optional, and needs a
[one-time setup](mix-it-up.md#let-the-beast-run-commands).

Click **Add command** and choose:

* **When the mood changes from ... to ...:** leave one at **Any mood** if it doesn't matter. "From any mood to angry" runs when
  the beast becomes angry, and "from angry to any mood" when it stops being angry.
* **Run this command:** one of your commands in Mix It Up, such as a chat command or an Action Group. Commands that belong to
  Mix It Up's events aren't offered, nor are its ready-made ones.
* **Values for the command:** optional texts that the command can use, so that one command can serve many moods.
  [Here's an example](mix-it-up.md#one-command-for-many-moods).
* **At most once every:** an optional limit. A lively chat can change the mood every few seconds, which is too much for a chat
  message or a sound.

> [!WARNING]
> Don't set a limit for commands that come in pairs, such as "lights red" and "lights back to normal". If one of them is
> skipped, the lights stay wrong.

When a raid surprises an angry beast for a few seconds, it becomes angry again afterwards. That counts as a change too, so a
command for "becomes angry" runs again.

### Testing a command

Click **Test** next to it. The command really runs, so it can post in chat or change your scene, but the beast's mood stays as
it is. Mix It Up only says that it accepted the command, so check yourself that it did what you want. Events you simulate in
the Live tab run commands too.

### If a command didn't run

The side panel shows a warning, and the Commands tab says why:

* **"Mix It Up isn't running, or its Developer API is turned off":** start Mix It Up, or
  [turn its Developer API on](mix-it-up.md#let-the-beast-run-commands).
* **"... no longer exists in Mix It Up":** the command was deleted there. Click the line and choose another one.
* **"... is turned off in Mix It Up":** switch the command on in Mix It Up.

The beast doesn't try again, since a late reaction would no longer fit. The warning goes away once a command runs again.

## Size and place: the Position tab

This tab shows your whole stream. Drag the beast to where it should stand; on stream, it moves when you let go. The arrow
buttons move it to a corner, an edge or the center, and the slider sets its size. If you use the vote meter, you can place
it in the same way. While there are no votes, this tab shows an example of it.

## Keeping and sharing beasts: the Backup & share tab

A [beast pack](glossary.md) is one file, ending in `.beastpack`, that holds a whole beast: its moods, images, groups with
triggers, commands, and size and position.

**Export my beast** saves yours as a beast pack. Give it to someone else, or use it to move your beast to another computer.

> [!NOTE]
> Whoever gets the file can see what's in it, such as the names of your redeems and of your commands in Mix It Up.

**Choose a beast pack** imports one. You see its moods first, and choose whether it replaces your beast. When it does:

* Your current beast is backed up first.
* The new beast shows on stream right away, and forgets what chat has asked for so far.
* Its commands do nothing until you choose one of your own for each, in the Commands tab. This way, a beast pack can't run
  anything in your Mix It Up.

**Undo** brings your old beast back, as long as you haven't changed anything else since.

A beast pack from an older Chat Beast works in a newer one. The other way around, it works unless it uses something that your version
doesn't have yet. Chat Beast then tells you which version made the pack, so you know to [update](install.md#updating).

### Backups

Chat Beast makes a backup each time another beast replaces yours. Click **Restore** next to one to go back to it. Your commands
come back too, and your current beast is backed up first.

Backups are in the folder `Backups`, [next to your beast](install.md#where-your-beast-is-saved). Chat Beast never deletes them,
so delete the ones you don't need anymore yourself.

### Starting a new beast

**Start a new beast** gives you an empty one to build from nothing: a single mood called "neutral", and no groups, triggers or commands.
Your current beast is backed up first, and **Undo** brings it back. Then:

1. In the Moods tab, give "neutral" your own image, and add your other moods.
2. In the Triggers tab, add a group, and then its triggers.

## Connecting OBS and your stream bot: the Setup tab

**OBS:** add a **Browser Source** to your scene. Click **Copy** in the Setup tab and paste the address into the source's URL.
Set its width and height to the size of your stream, such as 1920 and 1080. The source covers the whole stream, and the
Position tab sets where on it the beast stands.

**Mix It Up:** the tab lists the events that Mix It Up can send to your beast, those your triggers need first. Each line has a
file to download, and shows when the event last arrived. [Connect Mix It Up](mix-it-up.md) explains the steps. Below the
events, you see whether the beast can run commands in Mix It Up. If you're also on platforms other than Twitch, switch that on
below the events.

**Chat Beast:** which version you have and where your beast is saved, with buttons to open that folder and to quit. See
[Updating](install.md#updating) and [Where your beast is saved](install.md#where-your-beast-is-saved). You can also change:

* **Port:** a part of the address that OBS and Mix It Up use to reach your beast. Leave it alone unless
  [another program needs it](install.md#if-another-program-uses-the-port).
* **Open this page when Chat Beast starts:** switch it off if you don't need the admin page before every stream. The icon next to
  the clock still opens it.

## If the beast doesn't show in OBS

1. Make sure Chat Beast is running, and that you see the beast on the admin page.
2. In OBS, open the properties of the beast's Browser Source, and compare them with the Setup tab.
3. If it's still missing, OBS may have trouble with your graphics card. In OBS, open **Settings → Advanced**, turn off
   **Enable Browser Source Hardware Acceleration** under **Sources**, and restart OBS. This applies to all your Browser
   Sources, and you can turn it back on at any time.
