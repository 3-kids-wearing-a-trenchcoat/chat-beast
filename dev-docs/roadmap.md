# Roadmap

What's planned, in order. Component status is in the [status table](README.md#implementation-status).

## Groundwork

What was decided before and while building the first version. Some of it has changed since: groups of triggers replaced
overrides and priority levels, and the instant mode is now called Interrupt
([ADR 0054](decisions/0054-triggers-live-in-ranked-groups.md)).

- [x] Choose the development stack ([ADR 0004](decisions/0004-python-stack.md),
  [ADR 0005](decisions/0005-conda-for-environments.md))
- [x] Set up the documentation ([ADR 0006](decisions/0006-documentation-for-two-audiences.md))
- [x] Decide what the first end-to-end version includes ([below](#first-end-to-end-version))
- [x] Decide the code layout and dependency rules, and how they're enforced
  ([ADR 0008](decisions/0008-one-package-with-checked-import-rules.md))
- [x] Decide how the core runs and keeps time: how requests expire, and how tests control the clock
  ([ADR 0009](decisions/0009-synchronous-core-driven-by-a-fixed-tick.md))
- [x] Finalize standard event schema v1 and how bots send events ([Standard events](standard-events.md),
  [ADR 0011](decisions/0011-events-arrive-as-get-requests.md))
- [x] Define config schema v1 (traits, layers, triggers) and how migrations work
  ([ADR 0016](decisions/0016-config-as-json-in-one-folder-per-beast.md))
- [ ] Define the direct calls to the beast (`/request`). The rest of its local HTTP/WebSocket API is built: the event
  intake and the overlay's state stream. The admin GUI needs no endpoints of its own, as it runs in the same process
- [x] Decide how the local endpoints are protected: any website the streamer visits can send requests to localhost
  ([ADR 0012](decisions/0012-refuse-requests-from-other-websites.md))
- [x] Decide the testing strategy: which kinds of tests, and what every change needs
  ([ADR 0013](decisions/0013-test-every-behavior-mostly-with-fast-tests.md))
- [x] Make how chat's requests are decided pluggable
  ([ADR 0007](decisions/0007-state-decided-by-pluggable-decision-modes.md))
- [x] Specify the decision mode interface: what a mode receives, what it reports, what its display gets
  ([ADR 0010](decisions/0010-decision-modes-keep-their-own-state.md))
- [x] Specify the instant and vote modes precisely: minimum time, priority levels, expiry, the per-chatter rule,
  tie-breaking, margin ([ADR 0014](decisions/0014-priority-levels-and-the-starter-mode-rules.md))
- [x] Decide how the beast's images are chosen ([ADR 0015](decisions/0015-images-chosen-by-layers-with-rules.md))
- [x] Decide what happens when overrides overlap, or one event fires several triggers
  ([ADR 0017](decisions/0017-triggers-are-ranked-by-their-order.md))
- [x] Specify how overrides are set up on a trigger, including their duration
  ([ADR 0018](decisions/0018-one-action-per-trigger.md))
- [x] Decide which trigger types there are, and their conditions
  ([ADR 0019](decisions/0019-one-trigger-type-per-kind-of-event.md))
- [x] Verify the open Mix It Up details ([Mix It Up integration](mix-it-up-integration.md#what-was-tested))
- [ ] Talk to streamers: the events, emotes and moods they want, and whether they're Affiliate/Partner
- [x] Set up a Windows test environment for end-to-end tests with Mix It Up, and check the overlay in OBS there
  ([results](#first-end-to-end-version))

## First end-to-end version

> [!NOTE]
> **Built.** Everything in the list below is done.

The first thing that was built: the core, driven by a **dummy bot** instead of a real one, so it can be developed and
tested locally without other programs. The Mix It Up integration plugs into the same places.

**Included:**

* The event intake, a hand-written config file, simple triggers (reward name, emote), the mood trait with a default
  mood, and the beast overlay.
* The instant mode first, then the vote mode: two very different modes show whether the decision mode interface
  works.
* The dummy bot:
    * **Input:** a command-line script that sends fake events, one at a time or as scenarios (e.g. many chatters
      spamming emotes). It uses the same local HTTP endpoint as real bots, never a shortcut into the core, and also
      sends untidy data like a real bot's: values as URL text, missing fields, odd characters.
    * **Output:** a dummy adapter that logs the beast events it receives, such as "mood changed".

**Left out:** overrides, the vote meter, the admin GUI, the simulate panel, Mix It Up, beast packs and the Windows build. They have
all been built since, and overrides were then replaced by groups of triggers.

**Done when:**

1. One command starts it with a sample config and a few placeholder moods.
2. Instant mode: an event from the dummy bot changes the overlay's image without a page reload.
3. Vote mode: events from several fake chatters produce the right winner, and a chatter's new request replaces their
   old one.
4. When all votes expire, the beast returns to its default mood.
5. Each mood change is logged by the dummy adapter.
6. Changing modes takes only a config edit and a restart.
7. An invalid event gets a clear error and doesn't affect the beast.
8. Automated tests cover all of the above, including a Chromium check of the displayed image.

**Checked in OBS on Linux** (OBS 33.0.3, 2026-12-24): transparency, moods, position, the vote meter, reconnecting after
a restart, hiding and refreshing the source, a page that covers the whole stream
([ADR 0022](decisions/0022-the-overlay-covers-the-whole-stream.md)), and a 1000 x 1000 animated image, which ran at 30 fps
without skipped frames. The Browser Source stayed blank until its hardware acceleration was turned off, which wasn't
caused by the overlay ([details](development-setup.md#checking-the-overlay-in-obs)).

**Checked in OBS on Windows** (OBS 33.0.3 on Windows 11, 2026-12-24): the same things except position, all working,
including the animated image at 30 fps without skipped frames. The VM has no graphics card, so OBS turned the Browser
Source's hardware acceleration off by itself; with it on, the overlay hasn't been checked on Windows.

## Admin GUI

> [!NOTE]
> **Built.** All four steps below are done.

Built in four steps, each usable on its own. Watching and testing came first, so that the effect of each editing feature
was visible as it was added:

1. **Watch and test (built):** the live preview, the current mood, simulate buttons made from the beast's own triggers,
   and the recently received events with the trigger each one fired. Simulated events act on the real beast, and a "Back
   to default" button clears their effect ([ADR 0021](decisions/0021-simulated-events-act-on-the-real-beast.md)).
2. **Moods and images (built)** ([ADR 0024](decisions/0024-deleting-a-mood-asks-about-its-uses.md)), and the beast's
   size and position ([ADR 0025](decisions/0025-the-beast-is-placed-on-a-large-view.md)).
3. **The ranked trigger list (built)** ([ADR 0027](decisions/0027-triggers-are-edited-in-one-ranked-list.md)).
4. **The decision mode and its settings (built)** ([ADR 0028](decisions/0028-switching-the-decision-mode-asks-first.md)). Since then,
   these moved into groups of triggers that the streamer makes ([ADR 0055](decisions/0055-groups-are-edited-in-the-triggers-tab.md)).

The live beast stays visible beside the tabs that hold everything else
([ADR 0020](decisions/0020-admin-gui-in-tabs-beside-the-live-beast.md)). Each item is saved on
its own and applies at once ([ADR 0023](decisions/0023-each-item-is-saved-on-its-own.md)).

## Connecting Mix It Up

> [!NOTE]
> **Built.** Both steps below are done.

1. **The Setup tab** in the admin GUI (built), for adding the beast to OBS and connecting Mix It Up with ready-made files,
   one per event ([ADR 0033](decisions/0033-a-setup-tab-for-obs-and-the-stream-bot.md),
   [ADR 0034](decisions/0034-mix-it-up-files-are-offered-in-one-list-of-events.md),
   [ADR 0035](decisions/0035-twitch-events-by-default-generic-ones-on-request.md)). It shows which events have arrived
   ([ADR 0036](decisions/0036-the-setup-tab-shows-what-arrived-since-the-start.md)). This step includes the handling of
   values Mix It Up leaves unfilled ([ADR 0032](decisions/0032-unfilled-placeholders-count-as-missing.md)).
2. **Commands in Mix It Up** (built): the streamer sets up rules, such as running a command when the mood becomes angry
   ([ADR 0037](decisions/0037-commands-are-run-by-rules-about-the-beasts-state.md)):
    * Each rule holds its command and any values to pass to it
      ([ADR 0038](decisions/0038-a-rule-holds-its-commands-id-and-name.md),
      [ADR 0039](decisions/0039-commands-get-the-change-and-the-streamers-own-values.md)), and can have a cooldown
      ([ADR 0040](decisions/0040-each-rule-can-have-a-cooldown.md)).
    * They're set up and tested in a Commands tab, which also shows when a command can't run
      ([ADR 0041](decisions/0041-each-rule-can-be-tested-on-its-own.md),
      [ADR 0042](decisions/0042-the-rules-get-a-commands-tab.md),
      [ADR 0043](decisions/0043-commands-that-cant-run-are-skipped-and-shown.md)).

## Windows build

> [!NOTE]
> **Built.** The first release, 1.0.0, came out on 2026-12-28.

An installer puts Chat Beast on Windows, without Python ([ADR 0044](decisions/0044-windows-gets-an-installer.md)). It
asks where the beast is saved, and uninstalling keeps the beast unless the streamer chooses otherwise
([ADR 0045](decisions/0045-the-installer-asks-where-the-beast-is-saved.md)). If Chat Beast is already
there, it offers to update, reinstall or uninstall it ([ADR 0053](decisions/0053-the-installer-recognizes-an-installed-version.md)). While the program runs, it's an icon in the system tray
([ADR 0046](decisions/0046-on-windows-the-program-is-a-tray-icon.md)). GitHub builds the installer, and merging into `main`
publishes a version ([ADR 0047](decisions/0047-merging-into-main-releases-a-version.md)), with its section of the changelog as the
release notes ([ADR 0061](decisions/0061-release-notes-come-from-the-changelog.md)). The program's own settings, such as the
port, are in the Setup tab ([ADR 0048](decisions/0048-streamers-can-change-the-port.md),
[ADR 0049](decisions/0049-three-app-settings-to-start-with.md)).

**Checked on Windows 11** (2026-12-26): installing, starting twice, quitting from the tray, updating, a missing folder,
uninstalling with and without the beast, and reinstalling. On 2026-12-27: a taken port, changing it in OBS and Mix It Up, and
beast packs with 420 MB of images. On 2026-12-28: a new installation, following the streamer docs'
[quickstart](../docs/quickstart.md). Not checked: other Windows versions, and antivirus programs, as the
test machine has none running.

## Starter set

The first features, built as vertical slices. Each one brings its streamer guide in [`docs/`](../docs/index.md).

> [!NOTE]
> **Built.** Everything below is done.

| Capability | Notes |
|---|---|
| **User-defined moods** | A mood is a name and an image, defined by the streamer. Animated GIF/WebP/APNG works for free. |
| **Default mood** | Required; the beast falls back to it when nothing else is active. |
| **Triggers** | Sources: redeems, Bits, subs, raids, donations, chat content (emote names or words), custom events. Each trigger sends requests that last a set time. |
| **Groups of triggers** | The streamer makes groups and puts them in order. A higher group beats a lower one, and each has its own decision mode ([ADR 0054](decisions/0054-triggers-live-in-ranked-groups.md)). |
| **Emote and word requests** | Emotes and words in chat count as mood requests. In each message, the last one linked to a mood counts. A trigger can ignore capital letters and punctuation ([ADR 0058](decisions/0058-words-can-count-without-exact-spelling.md)). |
| **Mood as the first trait** | The mood is decided by groups of triggers ([Architecture](architecture.md#traits-groups-and-decision-modes)). |
| **Interrupt and Replace** | The newest request shows at once. Then the one before shows again, or it's lost. |
| **Take turns** | Each request waits until the ones before are done, e.g. to thank for raids and donations one after another. |
| **Vote** | One active request per chatter; their newest replaces the old one. Requests expire. The value with the most votes wins, with a margin against flicker. |
| **Vote meter** | A vote's display: the current tallies, on the same overlay as the beast. The streamer chooses when it shows, and which triggers bring it up ([ADR 0029](decisions/0029-the-vote-meter-is-part-of-the-overlay.md)). |
| **Commands in the bot** | Optional rules run commands in the bot when the beast's state changes ([Standard events](standard-events.md#beast-events)). |
| **Admin preview** | The live overlay embedded in the admin GUI. |
| **Simulate panel** | Fire fake events of any kind from the GUI, at the real beast. |
| **Beast packs** | Export and import a beast's config and images as one file. An imported beast replaces the current one, which is backed up first ([ADR 0050](decisions/0050-importing-a-beast-pack-replaces-the-beast.md)). An empty new beast works the same way ([ADR 0056](decisions/0056-a-new-beast-starts-empty.md)). The ids of the bot's commands are left out ([ADR 0038](decisions/0038-a-rule-holds-its-commands-id-and-name.md)), except in backups ([ADR 0051](decisions/0051-backups-keep-the-links-to-commands.md)). |

## Version 1.1

> [!NOTE]
> **Built.** Everything below is done.

* **Words in chat:** triggers for emotes are now for emotes or words, and can ignore capital letters and punctuation
  ([ADR 0058](decisions/0058-words-can-count-without-exact-spelling.md)).
* **Packs from newer versions:** if a beast pack or backup can't be opened because a newer Chat Beast made it, the message says which
  version that was ([ADR 0059](decisions/0059-packs-say-which-version-made-them.md)).
* **Packs from older versions** have to open in every newer one, which the tests check with a pack that 1.0.0 made
  ([ADR 0060](decisions/0060-every-older-pack-opens-in-every-newer-version.md)).

**Checked on Windows 11** (2026-12-29): updating from 1.0.0 with the installer, which left the beast unchanged, words in chat with
Mix It Up and OBS, importing a pack from 1.0.0, the message for a pack from a newer version, and going back to 1.0.0 and updating
again.

## Later

| Item | Why it waits |
|---|---|
| Speech bubble | Can be a regular OBS source for now. |
| Idle animations and transitions: each mood's look has steps. A start step plays once when the mood begins, such as a yawn, and a loop goes on until it ends. A step has an image, an optional movement of that image (such as breathing, bobbing or shaking) and a length | Needs more planning. It belongs to the mood and not to triggers, because the default mood has no trigger, and votes and expired requests change the mood too. Movements for the loop could come first, in a format that start steps can be added to. To check: whether a GIF starts from its first frame each time in OBS. An end step is harder, as it delays the next mood or gets cut off. For now, a mood's image can be an animated one. |
| Trigger sequences: one trigger asks for a mood, "then" another, and so on, each for a set time | Needs more planning. For now, two triggers for the same event in a group do this, with *Take turns* or *Interrupt*. Doesn't suit votes, where a vote would change its mood halfway. |
| Text-to-speech (several providers, moderation, audio sync) | A project of its own. |
| Text-to-speech profiles that switch on a timer | Mostly matters once text-to-speech exists. |
| Charge meter mode: requests fill a draining bar; a full bar switches the value for a while | After the starter modes. |
| Trigger conditions on subs (such as tiers and gifts) or on an event's extra fields | Subs wait until it's known what real ones send ([ADR 0019](decisions/0019-one-trigger-type-per-kind-of-event.md)). |
| Chat triggers with a regular expression instead of a list of words, so that any text that fits a pattern counts | Exact words, and ones that ignore capital letters and punctuation, come first. Needs protection against patterns so slow that they would hold up the beast, and a clear message for invalid ones. |
| Groups inside groups | Only if streamers need more than one level. |
| A limit to how many requests can wait in *Take turns* | Only if long lines turn out to be a problem. |
| Lottery mode: a random pick, with chances in proportion to the requests | After the starter modes. |
| Further decision modes | Added as ideas come up ([ADR 0007](decisions/0007-state-decided-by-pluggable-decision-modes.md)). |
| Several layers and attachment points ([ADR 0015](decisions/0015-images-chosen-by-layers-with-rules.md)) | The format supports them from the start; built once moods are solid. |
| Further traits: poses and toggleable accessories | Most useful with several layers. |
| Requests that last until changed, e.g. "sit" | Needed for poses, not for moods. Must not block lower groups forever. |
| Waypoints: spots on the screen the streamer defines, which triggers or votes send the beast to | After the starter set. The overlay already covers the whole stream ([ADR 0022](decisions/0022-the-overlay-covers-the-whole-stream.md)). |
| Wandering: the beast strolls around by itself, between waypoints or within an area | After waypoints. |
| Actions beside the mood: a redeem makes the beast bounce around the screen like a DVD screensaver, while its expression still follows the emotes | A trait of its own. Needs smarter handling of the beast's position on the screen, like waypoints and wandering. |
| Donation triggers that depend on the amount, such as "5 USD or more" | Mix It Up doesn't pass on the currency of most donations ([ADR 0057](decisions/0057-all-donations-count-the-same.md)). Needs a way to know it, such as a setting for the currency to assume. |
| Integrations beyond Mix It Up (Streamer.bot first) | The Mix It Up path came first, and now works end to end. |
| A Linux version, as an AppImage: one file for nearly all distros | Together with the first integration of a bot that supports Linux, such as Firebot, as Mix It Up is Windows-only. A trial build with PyInstaller started on Arch Linux (2026-12-27). Still needed: replacements for `windows.py`, and a way to quit without a tray icon, which GNOME doesn't show. |
| A built-in platform connection, for streamers without a bot | Only if streamers ask for it. |

## Open questions

* **Real redeems, cheers, raids, subs, follows and donations:** only simulated ones were tested, and this stays so for now. Twitch's
  own test events can't reach Mix It Up, and real ones need a second account, a live stream, or an Affiliate or Partner
  channel. We don't know what an anonymous cheer or gift sends as the user, or whether a real mass gift arrives once, as Mix It Up's
  docs say.
* **What streamers need:** which events and emotes they want to use, and how many are Affiliate/Partner (channel
  points and Bits need it).

## Risks

| Risk | Mitigation |
|---|---|
| We depend on third-party bots whose APIs we don't control. | Each bot is isolated in its adapter. |
| Two programs to set up instead of one. | Ready-made files to import, a Setup tab, a quickstart and a "recently received events" view. |
| Normalization edge cases (duplicate gift events, mixed currencies, missing ids) leak into the core. | The adapter rules in [Standard events](standard-events.md#normalization-rules). |
| The bots are Windows-only; development is on Linux. | HTTP-only integration, the simulate panel and a Windows VM for end-to-end tests. |
| A Windows VM can't reach the host's `localhost`, which the localhost-only rule requires. | Run the beast inside the VM for end-to-end tests, which also tests the Windows build. |
| Antivirus false positives on PyInstaller builds. | Install a folder build rather than ship a single exe ([ADR 0044](decisions/0044-windows-gets-an-installer.md)); consider Nuitka or code signing. |
