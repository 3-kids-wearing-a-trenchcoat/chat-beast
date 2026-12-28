# Install Chat Beast

> [!NOTE]
> **Implemented.** Everything on this page works. It was tried on Windows 11.

Chat Beast runs on 64-bit Windows. It's free, and needs no account. New to it? The [Quickstart](quickstart.md) takes you through
installing it and everything after that.

## Install it

1. Download **ChatBeastSetup** from the
   [newest version](https://github.com/3-kids-wearing-a-trenchcoat/chat-beast/releases/latest). It's listed under **Assets**.
2. Run it. Windows may warn you first, [as explained below](#if-windows-warns-you).
3. Choose where your beast is saved, or click **Next** to use the suggested folder in your documents.
4. Choose whether you want a shortcut on your desktop, and click **Next**.
5. Click **Install**, then **Finish**.

Chat Beast starts and opens its [admin page](admin.md) in your browser, with a sample beast to try out. The next steps are
adding your moods and connecting [OBS and Mix It Up](admin.md#connecting-obs-and-your-stream-bot-the-setup-tab).

### If Windows warns you

Chat Beast isn't signed with a paid certificate, so Windows doesn't know who made it. You may see **"Windows protected your
PC"**. Click **More info**, then **Run anyway**. Your browser may also ask whether you want to keep the download.

Only do this for a file you downloaded from the page above.

## Starting and quitting

Start Chat Beast from the Start menu before you stream. While it runs, it has a robot icon next to the clock. Windows often
hides such icons behind the small arrow there; you can drag it out.

* **To open the admin page,** click the icon, or start Chat Beast from the Start menu again.
* **To quit,** right-click the icon and choose **Quit**, or use the **Quit Chat Beast** button at the end of the admin page's
  Setup tab. Closing the browser doesn't stop the beast.

After you quit, OBS keeps showing the beast's last picture until you hide it there or start Chat Beast again.

## Updating

The admin page's Setup tab shows which version you have, with a link to all versions. Chat Beast doesn't look for new ones by
itself.

To update, quit Chat Beast, then download the newest version and run it. It shows which version you have. Leave **Update**
selected, click **Install**, then **Finish**. Your beast and your settings stay as they are.

If Chat Beast doesn't work properly, run the installer of the same version and choose **Reinstall**. You can also go back to an
older version, but it may not be able to open a beast that a newer version saved.

## Where your beast is saved

Everything about your beast is in the folder you chose, along with its backups and Chat Beast's settings. The Setup tab shows it
and can open it. Copy this folder to back up everything, or
[export your beast](admin.md#keeping-and-sharing-beasts-the-backup-share-tab) as one file.

**To move it,** quit Chat Beast, move the folder, and run the installer again. It says that the folder isn't there anymore, and asks for
its new place.

**To use another folder,** run the installer again and select the choice that ends with **change where my beast is saved**. If that
folder already has a beast, Chat Beast uses it. Otherwise, it starts there with a sample beast, and your own stays in the old
folder. The installer asks before it does that.

## Uninstalling

Uninstall Chat Beast in Windows' settings, under **Apps**, or run its installer again and choose **Uninstall**. Your beast is kept, so it's back when you install Chat Beast again. To
delete it too, with its backups, select **Also delete my beast** when you're asked.

## If Chat Beast doesn't start

A message says why:

* **"The folder with your beast isn't there anymore":** it was moved, renamed or deleted, or its drive isn't connected.
* **"Another program is using port 8420":** see [below](#if-another-program-uses-the-port).
* **Anything else:** please [report it](https://github.com/3-kids-wearing-a-trenchcoat/chat-beast/issues). The file
  `chat-beast.log`, in the folder with your beast, helps to find the cause. Look through it before you share
  it, as it can contain parts of what your stream bot sent.

### If another program uses the port

OBS and Mix It Up reach Chat Beast through a port, a number that only one program can use at a time. If another program already
has it, Chat Beast asks whether to use a different one from now on:

* **No** is best if you can close the other program. Close it, or restart your computer, and start Chat Beast again.
* **Yes** is best if you always need the other program. Chat Beast starts, and the Setup tab shows what to update in OBS and Mix
  It Up. Until you've done that, they can't reach the beast.

You can also change the port yourself, at the end of the Setup tab. It's used from the next start on.
