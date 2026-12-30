# Architecture Decision Records

This folder records Chat Beast's significant design decisions as
[Architecture Decision Records](https://adr.github.io/) (ADRs), in the format proposed by
[Michael Nygard](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions).

An ADR records a decision and the reasoning behind it, not whether it's implemented; implementation status is
tracked in the [status table](../README.md#implementation-status).

## Statuses

* **Proposed:** under consideration, not yet settled.
* **Accepted:** decided.
* **Amended:** still accepted, but part of it (named in its status) is changed by a later ADR, which is linked.
* **Superseded:** replaced by a later ADR, which is linked. Superseded ADRs are kept, not deleted, so the
  reasoning behind past decisions isn't lost.

ADRs aren't edited after they're accepted, other than to change their status. To change a decision, write a new
ADR that supersedes or amends the old one.

## Format

New ADRs are numbered in sequence, named `NNNN-short-title.md`, and have these sections: **Status**, **Context**,
**Decision** (with the options rejected and why) and **Consequences**.

## Index

| ADR | Title | Status |
|-----|-------|--------|
| [0001](0001-run-alongside-an-existing-stream-bot.md) | Run alongside an existing stream bot | Accepted, amended by [0007](0007-state-decided-by-pluggable-decision-modes.md) |
| [0002](0002-source-agnostic-core-fed-by-standard-events.md) | A source-agnostic core fed by standard events | Accepted |
| [0003](0003-mix-it-up-as-the-first-integration.md) | Mix It Up as the first integration | Accepted |
| [0004](0004-python-stack.md) | Python stack: FastAPI, pydantic, NiceGUI and a plain HTML/JS overlay | Accepted |
| [0005](0005-conda-for-environments.md) | Conda for environments | Accepted |
| [0006](0006-documentation-for-two-audiences.md) | Documentation for two audiences: a streamer site and developer docs | Accepted |
| [0007](0007-state-decided-by-pluggable-decision-modes.md) | State is decided by pluggable decision modes | Accepted, amended by [0014](0014-priority-levels-and-the-starter-mode-rules.md) and [0054](0054-triggers-live-in-ranked-groups.md) |
| [0008](0008-one-package-with-checked-import-rules.md) | One package with checked import rules | Accepted |
| [0009](0009-synchronous-core-driven-by-a-fixed-tick.md) | A synchronous core driven by a fixed tick | Accepted |
| [0010](0010-decision-modes-keep-their-own-state.md) | Decision modes keep their own state behind a small interface | Accepted, amended by [0026](0026-decision-modes-follow-edited-values.md), [0028](0028-switching-the-decision-mode-asks-first.md) and [0054](0054-triggers-live-in-ranked-groups.md) |
| [0011](0011-events-arrive-as-get-requests.md) | Events arrive as GET requests with everything in the URL | Accepted |
| [0012](0012-refuse-requests-from-other-websites.md) | Local endpoints refuse requests from other websites | Accepted |
| [0013](0013-test-every-behavior-mostly-with-fast-tests.md) | Test every behavior, mostly with fast tests | Accepted |
| [0014](0014-priority-levels-and-the-starter-mode-rules.md) | Priority levels replace weights, and the rules of the starter modes | Accepted, amended by [0054](0054-triggers-live-in-ranked-groups.md) |
| [0015](0015-images-chosen-by-layers-with-rules.md) | Images are chosen by layers with rules | Accepted |
| [0016](0016-config-as-json-in-one-folder-per-beast.md) | The config is JSON, in one folder per beast | Accepted, amended by [0045](0045-the-installer-asks-where-the-beast-is-saved.md) |
| [0017](0017-triggers-are-ranked-by-their-order.md) | Triggers are ranked by their order in the list | Superseded by [0054](0054-triggers-live-in-ranked-groups.md) |
| [0018](0018-one-action-per-trigger.md) | A trigger has one action: a request or an override | Superseded by [0054](0054-triggers-live-in-ranked-groups.md) |
| [0019](0019-one-trigger-type-per-kind-of-event.md) | One trigger type for each kind of event | Accepted, amended by [0057](0057-all-donations-count-the-same.md) |
| [0020](0020-admin-gui-in-tabs-beside-the-live-beast.md) | The admin GUI has tabs beside an always visible beast | Accepted |
| [0021](0021-simulated-events-act-on-the-real-beast.md) | Simulated events act on the real beast | Accepted |
| [0022](0022-the-overlay-covers-the-whole-stream.md) | The overlay covers the whole stream, with the beast placed on it | Accepted |
| [0023](0023-each-item-is-saved-on-its-own.md) | Each item is saved on its own, and applies at once | Accepted, amended by [0027](0027-triggers-are-edited-in-one-ranked-list.md) |
| [0024](0024-deleting-a-mood-asks-about-its-uses.md) | Moods are edited as cards, and deleting one asks about its uses | Accepted |
| [0025](0025-the-beast-is-placed-on-a-large-view.md) | The beast is placed on a large view of the screen | Accepted |
| [0026](0026-decision-modes-follow-edited-values.md) | Decision modes follow edited values | Accepted |
| [0027](0027-triggers-are-edited-in-one-ranked-list.md) | Triggers are edited in one ranked list | Accepted, amended by [0055](0055-groups-are-edited-in-the-triggers-tab.md) |
| [0028](0028-switching-the-decision-mode-asks-first.md) | Switching the decision mode asks first | Accepted, amended by [0055](0055-groups-are-edited-in-the-triggers-tab.md) |
| [0029](0029-the-vote-meter-is-part-of-the-overlay.md) | The vote meter is part of the overlay, and triggers can bring it up | Accepted, amended by [0054](0054-triggers-live-in-ranked-groups.md) |
| [0030](0030-the-words-of-a-message-count-as-emotes.md) | The words of a message always count as emotes | Accepted, amended by [0058](0058-words-can-count-without-exact-spelling.md) |
| [0031](0031-the-streamer-docs-are-published-by-github-actions.md) | The streamer docs are published by GitHub Actions | Accepted |
| [0032](0032-unfilled-placeholders-count-as-missing.md) | Unfilled placeholders count as missing | Accepted, amended by [0057](0057-all-donations-count-the-same.md) |
| [0033](0033-a-setup-tab-for-obs-and-the-stream-bot.md) | A Setup tab for OBS and the stream bot | Accepted |
| [0034](0034-mix-it-up-files-are-offered-in-one-list-of-events.md) | Mix It Up files are offered in one list of events | Accepted |
| [0035](0035-twitch-events-by-default-generic-ones-on-request.md) | Twitch events by default, generic ones on request | Accepted |
| [0036](0036-the-setup-tab-shows-what-arrived-since-the-start.md) | The Setup tab shows what arrived since the start | Accepted |
| [0037](0037-commands-are-run-by-rules-about-the-beasts-state.md) | Commands are run by rules about the beast's state | Accepted |
| [0038](0038-a-rule-holds-its-commands-id-and-name.md) | A rule holds its command's id and name | Accepted |
| [0039](0039-commands-get-the-change-and-the-streamers-own-values.md) | Commands get the change and the streamer's own values | Accepted |
| [0040](0040-each-rule-can-have-a-cooldown.md) | Each rule can have a cooldown | Accepted |
| [0041](0041-each-rule-can-be-tested-on-its-own.md) | Each rule can be tested on its own | Accepted |
| [0042](0042-the-rules-get-a-commands-tab.md) | The rules get a Commands tab | Accepted |
| [0043](0043-commands-that-cant-run-are-skipped-and-shown.md) | Commands that can't run are skipped, and the admin GUI shows it | Accepted |
| [0044](0044-windows-gets-an-installer.md) | Windows gets an installer | Accepted |
| [0045](0045-the-installer-asks-where-the-beast-is-saved.md) | The installer asks where the beast is saved | Accepted, amended by [0053](0053-the-installer-recognizes-an-installed-version.md) |
| [0046](0046-on-windows-the-program-is-a-tray-icon.md) | On Windows, the program is a tray icon | Accepted, amended by [0049](0049-three-app-settings-to-start-with.md) |
| [0047](0047-merging-into-main-releases-a-version.md) | Merging into main releases a version | Accepted, amended by [0061](0061-release-notes-come-from-the-changelog.md) |
| [0048](0048-streamers-can-change-the-port.md) | Streamers can change the port | Accepted |
| [0049](0049-three-app-settings-to-start-with.md) | Three app settings to start with | Accepted |
| [0050](0050-importing-a-beast-pack-replaces-the-beast.md) | Importing a beast pack replaces the beast | Accepted |
| [0051](0051-backups-keep-the-links-to-commands.md) | Backups keep the links to commands | Accepted |
| [0052](0052-beast-packs-are-zip-files-with-their-own-tab.md) | Beast packs are ZIP files, with their own tab | Accepted, amended by [0059](0059-packs-say-which-version-made-them.md) |
| [0053](0053-the-installer-recognizes-an-installed-version.md) | The installer recognizes an installed version | Accepted |
| [0054](0054-triggers-live-in-ranked-groups.md) | Triggers live in ranked groups, each with its own decision mode | Accepted, amended by [0057](0057-all-donations-count-the-same.md) |
| [0055](0055-groups-are-edited-in-the-triggers-tab.md) | Groups are edited in the Triggers tab | Accepted |
| [0056](0056-a-new-beast-starts-empty.md) | A new beast starts empty | Accepted |
| [0057](0057-all-donations-count-the-same.md) | All donations count the same | Accepted |
| [0058](0058-words-can-count-without-exact-spelling.md) | Words in chat can count without exact spelling | Accepted |
| [0059](0059-packs-say-which-version-made-them.md) | Packs say which version made them | Accepted |
| [0060](0060-every-older-pack-opens-in-every-newer-version.md) | Every older pack opens in every newer version | Accepted |
| [0061](0061-release-notes-come-from-the-changelog.md) | Release notes come from the changelog | Accepted |
