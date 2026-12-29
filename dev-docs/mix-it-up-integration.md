# Mix It Up integration

> [!IMPORTANT]
> **Partially implemented.** Mix It Up can send events to the beast, set up with ready-made files, and the beast can run
> commands in Mix It Up. It doesn't accept direct calls (`/request`) yet.

Mix It Up is the first bot integration, because real feedback can come soonest from
streamers who use it ([ADR 0003](decisions/0003-mix-it-up-as-the-first-integration.md)).

**Key constraint:** Mix It Up's Developer API (`http://localhost:8911/api/v2`) is request/response only. It can run
commands, send chat and read users and counters, but it doesn't push events to other programs. So Mix It Up calls
the beast, not the other way around.

## Inbound: Mix It Up to the beast

Each relevant Mix It Up event command gets a **Web Request** action. The action sends a
[standard event](standard-events.md) to the beast's local endpoint, with every value in the URL. Each URL starts like this:

```
http://localhost:<port>/event?kind=<kind>&platform=$streamingplatform&user_id=$userid&user=$username
```

What follows depends on the event, and then comes `&label=<label>`:

| Event | Label | Kind | Values |
|---|---|---|---|
| Chat message | `chat` | `chat` | `text=$message&emotes=$messageemotes` |
| Redeem | `redeem` | `redeem` | `reward=$rewardname&text=$message&amount=$rewardcost&unit=points` |
| Cheer | `cheer` | `cheer` | `text=$message&amount=$bitsamount&unit=bits` |
| Raid | `twitch-raid`, `generic-raid` | `raid` | `amount=$raidviewercount&unit=viewers` |
| Follow | `twitch-follow`, `generic-follow` | `follow` | None |
| New sub | `twitch-sub`, `generic-sub` | `sub` | `text=$message` |
| Renewed sub | `twitch-resub`, `generic-resub` | `sub` | `text=$message` |
| Gifted sub | `twitch-gift`, `generic-gift` | `sub` | None |
| Mass gifted subs | `twitch-mass-gift`, `generic-mass-gift` | `sub` | `amount=$subsgiftedamount&unit=subs` |
| Donation | `donation` | `donation` | `text=$donationmessage&amount=$donationamountnumber&unit=$donationcurrency` |

They're defined in `src/chat_beast/adapters/mix_it_up.py`, which also takes the label out of events that arrive and drops
values that weren't filled in. It does that for every event, because events don't say which bot sent them.

| Mix It Up event | Useful special identifiers |
|---|---|
| Chat Message Received | `$message`, `$messageemotes` (comma-separated names), `$messageemotecount`, user identifiers |
| Twitch Channel Points Redeemed | `$rewardname`, `$rewardcost`, `$message` |
| Twitch Channel Bits Cheered | `$bitsamount`, `$message`, `$messagenocheermotes`, `$isanonymous` |
| Twitch Channel Raided | `$raidviewercount` |
| Twitch Channel Followed | None besides the user identifiers |
| Twitch Channel Subscribed | `$usersubplan` (`Prime`, `Tier 1`, …), `$message`, `$usersubdurationmonths` |
| Twitch Channel Resubscribed | `$usersubplan`, `$message`, `$usersubmonths`, `$usersubstreak` |
| Twitch Channel Subscription Gifted | `$usersubplan`, `$targetusername` (who received it), `$isanonymous`; the user is the giver |
| Twitch Channel Mass Subscriptions Gifted | `$subsgiftedamount`, `$usersubplan`, `$isanonymous`; the user is the giver |
| Generic Donation (and per-service donation events) | `$donationamountnumber`, `$donationcurrency`, `$donationmessage`, `$donationsource` |

Mix It Up also has **Generic** versions of the follow, sub and raid events, which cover several platforms. They know fewer
values (e.g. no `$usersubpoints`), and if a streamer sets up both versions, both run. `$streamingplatform` gives the
platform's name (`Twitch`). The beast tells chatters apart by platform too, so all ready-made URLs send it in the same way,
and the adapter ignores upper and lower case.

**Subs are four events:** new, renewed, gifted and mass gifted. A mass gift doesn't arrive twice by default: according to
Mix It Up's docs, its setting "Mass Gifted Subs Filter Amount" decides whether the individual gifts or the mass gift are
reported. Ours was on and set to 1, so a gift of two or more subs is one mass gift. With the filter off or at 0, both arrive.

`$userid` is Mix It Up's own id for the user, not the platform's. That's enough to tell chatters apart.

`$messageemotes` lists a message's emotes in order, with repeats, and is empty when there are none. Twitch's own emotes
are always included. BetterTTV and FrankerFaceZ emotes only count once "Show BetterTTV Emotes" and "Show FrankerFaceZ
Emotes" are turned on in Mix It Up's chat settings (off by default; Mix It Up must be restarted). **7TV emotes aren't
listed**, and we found no setting for them. Emote triggers work for all of these anyway, because they also check the
message's words ([ADR 0030](decisions/0030-the-words-of-a-message-count-as-emotes.md)).

The recommended setup is **forward events, map in the beast**: one forwarding action per event, set up once,
with all mapping done in the beast's GUI. Direct calls (e.g. `/request?trait=mood&value=angry`), for
streamers who prefer to keep their logic in Mix It Up, are planned.

## Outbound: the beast to Mix It Up

The streamer sets up rules such as "when the mood becomes angry, run this command"
([ADR 0037](decisions/0037-commands-are-run-by-rules-about-the-beasts-state.md)). When one applies, the beast calls Mix It Up's
API to run the command (`POST /commands/{id}`), passing `$beasttrait`, `$beastold`, `$beastnew` and the
streamer's own values, such as `$beastmessage`, as special identifiers
([ADR 0039](decisions/0039-commands-get-the-change-and-the-streamers-own-values.md)). The beast can list Mix It Up's
commands (`GET /commands`) to offer them in a dropdown. This needs the Developer API enabled in Mix It Up's
Services page. The rules are in the admin GUI's Commands tab, and the connection is part of its Setup tab
([ADR 0042](decisions/0042-the-rules-get-a-commands-tab.md)).

How Mix It Up behaves, and what the adapter does about it:

* **Running a disabled command succeeds, but does nothing.** So the adapter looks the command up first, and reports it if it's
  turned off or gone. Mix It Up never says whether a command worked.
* **`GET /commands` gives 25 commands unless `pageSize` asks for more.** The adapter leaves out the types `Event` and `PreMade`:
  running an event's command would tell the beast about something that didn't happen, and the ready-made ones answer a chatter.
* **The command's own requirements still apply,** such as a cooldown set in Mix It Up. The beast doesn't send
  `IgnoreRequirements`.
* **Names of passed values** are sent without the `$`, and Mix It Up ignores upper and lower case. It fills in longer names first,
  so `$beastnews` works beside `$beastnew`. A name that wasn't passed stays in the text, but an empty value is filled in.
* **Passed values aren't filled in again with each other:** `$beastnew` inside the streamer's own value stays as it is.
* **Commands run in the order they were requested.**

## Ready-made setup files

The command editor exports a command to a `.miucommand` file, which is plain JSON containing the URL. Ours have the same
structure. An import only adds the actions to the command that's open, below the ones it has, so the streamer needs one file
per event, and still opens each event and saves it. Opening a file from Windows did nothing in our portable copy of Mix It Up.
Each file still has Mix It Up's own number for its event (`EventType`), read from its settings.

The admin GUI's Setup tab offers these files in one list of all events, with those the beast's triggers use first. Each
event also gets a button that copies its URL
([ADR 0034](decisions/0034-mix-it-up-files-are-offered-in-one-list-of-events.md)). The files use Mix It Up's Twitch events,
with an unobtrusive option that switches to the generic ones for streamers on other platforms
([ADR 0035](decisions/0035-twitch-events-by-default-generic-ones-on-request.md)). Each URL carries a label that says which
event it's for, so that the tab can show when each one last arrived
([ADR 0036](decisions/0036-the-setup-tab-shows-what-arrived-since-the-start.md)).

## Gotchas

* **An identifier that's unknown or empty stays in the text**, so the beast receives `$message` literally. That includes
  `$donationcurrency` when Mix It Up doesn't know the currency. The beast treats such values as missing
  ([ADR 0032](decisions/0032-unfilled-placeholders-count-as-missing.md)). If a shorter
  identifier matches its beginning, that part is replaced: in the cheer test, `$messageemotes` arrived as the message
  followed by `emotes`. Only use identifiers the event has.
* **Most donations have no currency.** In [Mix It Up's source code](https://github.com/MixItUpBot/Desktop) (read on 2026-12-28), only
  the ones from Tiltify and JustGiving do. Streamlabs, StreamElements, Ko-fi, TipeeeStream and the others don't pass it on. So
  donation triggers don't look at the amount ([ADR 0057](decisions/0057-all-donations-count-the-same.md)). The URL still sends the
  amount and the currency, so that streamers don't have to import the file again if that changes.
* **`$streamingplatform` is `All` for a donation,** and `Twitch` for Twitch's redeems, cheers, raids, follows and subs, according to the
  same source code. So a donor's request and their emotes count as two chatters in a vote.
* **`$donationamount` is for display** (`$12.34`, or `12,34 €` with German formatting), and the beast rejects it. Use
  `$donationamountnumber`, which stayed `12.34` in both.
* **Many events count once per user until Mix It Up restarts,** such as follows, subs and raids on Twitch.
* **User-generated values go in the URL, not the body.** Mix It Up URL-encodes special identifiers in URLs but
  inserts them unescaped into the body, so a `"` in a chat message would break a JSON body.
* **Web Request actions time out after 10 seconds.** The beast acknowledges at once and processes afterwards.
* **Neither side authenticates callers.** Both Mix It Up's API and the beast's intake must bind to localhost only.
* **Mix It Up is Windows-only.** End-to-end tests need a Windows VM or a Windows machine; see
  [Development setup](development-setup.md#testing-with-mix-it-up).

## What was tested

With Mix It Up 1.9.5 and 1.9.6 on Windows 11, on 2026-12-24 and 2026-12-25 unless another date is given:

* **Real chat messages** in a Twitch channel: emotes, quotes, `&`, `%`, `#`, accented letters and emoji all arrived
  intact.
* **Simulated redeems, cheers and raids**, with the test button of each event command. Its dialog lets you choose the
  values. The right triggers fired, and amounts below a trigger's minimum fired nothing.
* **Simulated follows, subs, gifted subs, mass gifts and donations**, in the same way. All arrived and fired the right
  triggers, except donations without a currency. Those fire them too since
  [ADR 0057](decisions/0057-all-donations-count-the-same.md). In the test dialog, the currency is empty until you fill it in.
* **The Setup tab's files** for all ten events and the six generic versions: imported, then run with the test buttons. All
  arrived with the right values and label. Some were downloaded with Edge from the page itself, and the rest generated by the
  same code. For generic events, chat messages and donations, the test dialog's platform is `All`. What it is for real
  ones is only known from Mix It Up's source code (see [Gotchas](#gotchas)).
* **Donation amounts with German number formatting,** also with Mix It Up 1.9.6, using the test dialog's values.
* **The Developer API:** listing the commands, and running one with special identifiers passed to it. It listened on
  localhost only.
* **Rules that run commands** (2026-12-26, Mix It Up 1.9.6): set up in the Commands tab, then run with "Test" and by a simulated
  redeem. Quotes, `&`, `%`, accented letters and emoji in the streamer's own values arrived intact, and a value was filled in in
  the path of a sound file. The admin GUI showed the right problem for a command that was turned off or deleted, and for
  Mix It Up being closed, which took about 2.4 seconds to notice. That scene and source names are filled in too is only known from
  [Mix It Up's source code](https://github.com/MixItUpBot/Desktop).
* **Groups of triggers** (2026-12-28, Mix It Up 1.9.6 and the installed program): an emote, a redeem, a donation without a currency and
  a raid, run through the Developer API. The groups took over from each other in the right order, also in OBS.
* **The quickstart** (2026-12-28, Mix It Up 1.9.6, OBS 33.0.3): its steps up to the reaction in OBS, from a new installation. The
  emote was sent through the Developer API instead of typed in chat.
* **Words in chat** (2026-12-29, Mix It Up 1.9.6, OBS 33.0.3 and the installed version 1.1.0): messages with other capital letters,
  punctuation and quotes, sent through the Developer API. The right words counted, also in OBS.

Still to verify: see [Open questions](roadmap.md#open-questions).

## Sources

[Developer API](https://mixitup.bot/docs/reference/developer-api) ·
[Web Request action](https://mixitup.bot/docs/actions/web-request-action) ·
[Special identifiers](https://mixitup.bot/docs/reference/special-identifiers) ·
[Events](https://mixitup.bot/docs/events) · [Chat](https://mixitup.bot/docs/chat) ·
[Webhooks](https://mixitup.bot/docs/webhooks)
