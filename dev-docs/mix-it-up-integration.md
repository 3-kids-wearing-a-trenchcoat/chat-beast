# Mix It Up integration

> [!WARNING]
> **Not yet implemented.** This describes the planned design.

Mix It Up is the first bot integration, because real feedback can come soonest from
streamers who use it ([ADR 0003](decisions/0003-mix-it-up-as-the-first-integration.md)).

**Key constraint:** Mix It Up's Developer API (`http://localhost:8911/api/v2`) is request/response only. It can run
commands, send chat and read users and counters, but it doesn't push events to other programs. So Mix It Up calls
the beast, not the other way around.

## Inbound: Mix It Up to the beast

The streamer adds a **Web Request** action to each relevant Mix It Up event command. The action sends a
[standard event](standard-events.md) to the beast's local endpoint, with every value in the URL:

```
http://localhost:<port>/event?kind=chat&platform=twitch&user_id=$userid&user=$username&text=$message&emotes=$messageemotes
```

| Mix It Up event | Useful special identifiers |
|---|---|
| Chat Message Received | `$message`, `$messageemotes` (comma-separated names), `$messageemotecount`, user identifiers |
| Twitch Channel Points Redeemed | `$rewardname`, `$rewardcost`, `$message` |
| Twitch Channel Bits Cheered | `$bitsamount`, `$message` |
| Subs, follows, raids | `$usersubmonths`, `$subsgiftedamount`, `$raidviewercount`, … |
| Generic Donation (and per-service donation events) | `$donationsource`, `$donationamount` |

`$userid` is Mix It Up's own id for the user, not the platform's. That's enough to tell chatters apart.

The recommended setup is **forward events, map in the beast**: about six generic forwarding actions, set up once,
with all mapping done in the beast's GUI. The beast's API also accepts direct calls (e.g. `/request?trait=mood&value=angry`) for
streamers who prefer to keep their logic in Mix It Up.

## Outbound: the beast to Mix It Up

On a beast event such as "mood changed", the beast calls Mix It Up's API to run a command the streamer chose
(`POST /commands/{id}`), passing `oldmood` and `newmood` as special identifiers. The beast can list Mix It Up's
commands (`GET /commands`) to offer them in a dropdown. This needs the Developer API enabled in Mix It Up's
Services page.

## Gotchas

* **User-generated values go in the URL, not the body.** Mix It Up URL-encodes special identifiers in URLs but
  inserts them unescaped into the body, so a `"` in a chat message would break a JSON body.
* **Web Request actions time out after 10 seconds.** The beast acknowledges at once and processes afterwards.
* **Neither side authenticates callers.** Both Mix It Up's API and the beast's intake must bind to localhost only.
* **Mix It Up is Windows-only.** End-to-end tests need a Windows VM or a Windows machine; see
  [Development setup](development-setup.md#testing-with-mix-it-up).

Still to verify: see [Open questions](roadmap.md#open-questions).

## Sources

[Developer API](https://mixitup.bot/docs/reference/developer-api) ·
[Web Request action](https://mixitup.bot/docs/actions/web-request-action) ·
[Special identifiers](https://mixitup.bot/docs/reference/special-identifiers) ·
[Events](https://mixitup.bot/docs/events) · [Chat](https://mixitup.bot/docs/chat) ·
[Webhooks](https://mixitup.bot/docs/webhooks)
