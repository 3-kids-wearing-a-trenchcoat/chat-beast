# Quickstart

> [!NOTE]
> **Implemented.** Everything on this page works. It was tried on Windows 11 with OBS 33 and Mix It Up 1.9.6.

At the end of this page, you type an emote in your own chat, and a beast reacts in OBS. You don't have to be live for it, or be
a Twitch Affiliate. The beast is a robot for now; you give it your own images afterward.

## Before you start

You need these on the computer you stream from:

* **Windows**, 64-bit.
* **OBS Studio**, with a scene to put the beast in.
* **[Mix It Up](https://mixitup.bot/)**, logged in to your channel.

## 1. Install Chat Beast

1. Download **ChatBeastSetup** from the
   [newest version](https://github.com/3-kids-wearing-a-trenchcoat/chat-beast/releases/latest). It's listed under **Assets**.
2. Run it. If Windows says that it **protected your PC**, click **More info**, then **Run anyway**.
   [Why it says that](install.md#if-windows-warns-you).
3. Click **Next** until you see **Install**. You don't have to change anything on the way.
4. Click **Install**, then **Finish**.

![The installer asks where your beast should be saved, and suggests a folder in your documents.](images/quickstart/installer.png)

**It worked if** a page with a gray robot opens in your browser. This is the admin page, where you control everything. If you
close it, click the robot icon next to the clock to open it again. Windows may hide that icon behind the small arrow there.

## 2. See it react

The admin page opens on the **Live** tab. Under **Simulate**, click **Chat: PogChamp**. This acts as if someone had used that
emote in your chat.

**It worked if** the robot throws its arms up. After 30 seconds, it calms down again.

![The Live tab after a click on "Chat: PogChamp". The robot is happy.](images/quickstart/live.png)

## 3. Put it in OBS

1. On the admin page, open the **Setup** tab. Under **OBS**, click **Copy** next to the URL.
2. In OBS, select your scene, and click **+** under **Sources**.
3. Choose **Browser**, then **Add a new Browser**. In older versions of OBS, give the source a name and click **OK** instead.
4. Paste the address into **URL**, replacing what's there.
5. Set **Width** and **Height** to the size of your stream, such as 1920 and 1080. Leave the rest as it is.
6. Click **OK**.

![The Browser Source's properties in OBS, with the beast's URL, a width of 1920 and a height of 1080.](images/quickstart/obs-properties.png)

**It worked if** the robot stands in the bottom right corner of your scene. If you don't see it, move the source to the top of
the list. If that doesn't help, see [If the beast doesn't show in OBS](admin.md#if-the-beast-doesnt-show-in-obs).

Leave the source as large as your stream. To move the beast or change its size, use the admin page's **Position** tab.

## 4. Connect your chat

Now Mix It Up has to tell the beast what's said in your chat. You set this up once.

1. On the admin page, open the **Setup** tab. Find **Chat messages** under **Your triggers need these**, and click **Download**.
   Don't open the file.

    ![The line "Chat messages" in the Setup tab, with its Download button.](images/quickstart/setup-chat.png)

2. In Mix It Up, open the menu at the top left and choose **Events**. Scroll down to **Chat** and click it.
3. Next to **Chat Message Received**, click **Add Command**. A window opens.

    ![The Chat group in Mix It Up's events. "Add Command" next to "Chat Message Received" is marked.](images/quickstart/mix-it-up-add.png)

4. At the bottom of that window, click the last button (**1** in the picture) and choose the file you downloaded. A line called
   "Chat Beast" appears.
5. Click the button with the floppy disk (**2** in the picture) to save.

    ![The buttons at the bottom of the window. The last one is marked 1, and the one with the floppy disk 2.](images/quickstart/mix-it-up-import.png)

If there's no **Add Command** button, you already have a command for chat messages.
[Add the file to it](mix-it-up.md#if-the-event-already-has-a-command) instead.

## 5. Try it for real

Type `PogChamp` in your own chat, with exactly these capital letters.

**It worked if** the robot in OBS is happy. The box in the other corner is the [vote meter](glossary.md): with the sample beast,
emotes are votes, and the mood with the most votes wins.

![The happy robot in OBS, with a vote meter that shows one vote for "happy".](images/quickstart/obs-result.png)

If nothing happens, look at **Chat messages** in the Setup tab:

* **"Nothing received since the beast was started":** the message didn't reach the beast. Make sure Mix It Up is running and
  shows your message in its own chat, then check step 4.
* **"Last received", with a time:** the message arrived, but it didn't have an emote the beast knows. Check the spelling.

## 6. Make it yours

**Give it your own image.** In the **Moods** tab, click a mood, such as "happy", and choose an image with a transparent
background. Click **Save**. Do the same for the other moods, and delete the ones you don't want.

**Let it react to another emote.** In the **Triggers** tab, click **Add trigger**. Under **When**, choose **Emotes or words are used in
chat**. Type the emote's name exactly as it's written in chat, and choose a mood and how long it lasts. Then click **Save**.
[Ordinary words](admin.md#adding-and-changing-triggers) work too.

![The form for a new trigger: the emote LUL makes the beast happy for one minute.](images/quickstart/trigger.png)

Changes are saved right away and show in OBS at once. If you don't like one, click **Undo**.

## When you stream

Start Chat Beast from the Start menu, along with OBS and Mix It Up. That's all: they stay connected.

## Where to go next

* **React to redeems, Bits, subs, raids and donations:** add a trigger, then
  [connect its event](mix-it-up.md#connect-an-event) the way you connected your chat. The sample beast already has triggers for
  raids and for two redeems. Change the redeems' names to those of your own.
* **Choose what beats what**, and whether chat votes or takes turns: [groups](admin.md#what-chat-can-do-the-triggers-tab).
* **Change or hide the vote meter:** [its settings](admin.md#the-vote-meter).
* **Switch scenes or play sounds when the mood changes:** [commands](admin.md#what-the-beast-can-do-the-commands-tab).
* **Build a beast from nothing**, without the robot: [starting a new beast](admin.md#starting-a-new-beast).
