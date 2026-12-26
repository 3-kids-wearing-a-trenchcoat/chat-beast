# Connect Mix It Up

> [!NOTE]
> **Implemented.** Everything on this page works. It was tried with Mix It Up 1.9.6.

Mix It Up tells your beast what happens on your stream: chat messages, redeems, raids and so on. You connect each kind of
event once, with a file you download from Chat Beast. If you like, the beast can also
[run commands in Mix It Up](#let-the-beast-run-commands) when its mood changes.

Before you start, Chat Beast and Mix It Up must both be running, on the same computer.

## Which events to connect

Open the [admin page](admin.md) at <http://localhost:8420/admin> and go to the **Setup** tab. Under **Your triggers need
these**, you see the events that your [triggers](glossary.md) react to. Those are the only ones you have to connect. The
others are listed below, in case you want to be ready for later.

If you have a trigger for subs, connect all four kinds: new, renewed, gifted and mass gifted. Mix It Up treats each one as an
event of its own.

## Connect an event

1. In the Setup tab, click **Download** next to the event. Don't open the file; you need it in step 4.
2. In Mix It Up, open **Events** in the menu, then the event's group, such as **Twitch**. The Setup tab names the group and
   the event.
3. Click **Add Command** next to the event. A window opens.
4. At the bottom of that window, click the last button, **Import Actions From File**, and choose the file. An action called
   "Chat Beast" appears.
5. Click the save button at the bottom, the one with the floppy disk.

### If the event already has a command

Then there's no **Add Command** button. Click the edit button (the pencil) instead, and import the file there. Your own
actions stay, and the "Chat Beast" action is added below them. Import each file only once, or the event counts twice.

## Check that it works

In Mix It Up, click the play button next to the event, then **Test Command**. In the Setup tab, the event's line changes to
**Last received**, with the time.

> [!WARNING]
> A test acts on the real beast, so it also shows on stream. If you added the file to a command of your own, the test runs
> your other actions too.

After you restart Chat Beast, every line says **Nothing received since the beast was started** again. That's normal: your
events are still connected.

If the event arrives but the beast doesn't react, the [Live tab](admin.md#recently-received-events) shows what arrived and
whether it fired a trigger. Test events use made-up values, such as a redeem called "Test Reward", so they often fire none.

## If you also stream on other platforms

At the bottom of the Setup tab, switch on **I also stream on platforms other than Twitch**. Raids, follows and subs then use
Mix It Up's generic events, which cover several platforms. Which ones depends on the event, and Mix It Up's documentation
[lists them](https://mixitup.bot/docs/events).

Connect either the Twitch version or the generic version of an event, never both, or it counts twice. If you connected the
Twitch version before, delete that command in Mix It Up, or only its "Chat Beast" action if the command does other things too.

## Let the beast run commands

The beast can run your Mix It Up commands when its mood changes, for example to play a roar when it becomes angry. For that,
turn on Mix It Up's Developer API once:

1. In Mix It Up, open **Services** in the menu, then **Developer API**.
2. Click **Connect**.
3. In Chat Beast's Setup tab, click **Check** under **Running commands**. It should say **Connected**.

Leave Mix It Up's option **Open To Local Network** off. The beast doesn't need it, and with it on, other devices could run your
commands.

Then choose what runs when in the [Commands tab](admin.md#what-the-beast-can-do-the-commands-tab).

### One command for many moods

A command can use these texts wherever Mix It Up accepts its special identifiers, such as in a chat message, a scene's name or
the path of a sound file:

| In Mix It Up | What it is |
|---|---|
| `$beastnew` | The new mood, such as `angry` |
| `$beastold` | The mood before |
| `$beasttrait` | What changed. For now, that's always `mood` |
| `$beast` and a name | A value of your own, such as `$beastmessage` |

Say you want the beast to announce its mood in chat, with other words for each mood:

1. In Mix It Up, create an Action Group called "Beast reacts" with a **Chat** action that says `$beastmessage`.
2. In the Commands tab, add a command from any mood to "angry" that runs "Beast reacts". Click **Add value**, and give it the name
   `message` and the value `RUN! It's furious!`.
3. Add another one to "sleepy" with the value `Shhh...`, and so on.

Names can only have letters and digits. If a command uses a value that you didn't add, its name appears as it is, such as
`$beastmessage` in chat.

## If something doesn't work

* **"Nothing received" after a test:** make sure Chat Beast is running, and that the event's command in Mix It Up is switched
  on and has the "Chat Beast" action.
* **Donations don't fire a trigger with a minimum:** some donation services don't give the currency, and the Live tab then
  says that it's missing. Such donations only fire triggers without a minimum amount.
* **BetterTTV, FrankerFaceZ and 7TV emotes:** these work without any settings in Mix It Up.
* **You started Chat Beast with another port:** the files contain the address, so download and import them again.

## Making the web request yourself

If you'd rather not import a file, click **Copy URL** next to the event. In Mix It Up, add a **Web Request** action to the
event's command and paste the URL.

This also works for things that aren't in the list. For a trigger on a **custom event**, add a Web Request action to any
command in Mix It Up, with this URL and your event's name at the end:

```
http://localhost:8420/event?kind=custom&platform=$streamingplatform&user_id=$userid&user=$username&name=my-event
```
