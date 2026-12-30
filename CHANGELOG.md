# Changelog

What's new in each version of Chat Beast. A version's section here becomes its release notes on the
[Releases page](https://github.com/3-kids-wearing-a-trenchcoat/chat-beast/releases).

## 1.1.0

### What's new

* **Triggers for words, not just emotes.** The trigger "Emotes are used in chat" is now "Emotes or words are used in chat".
* **"Ignore capital letters and punctuation"**, a new switch on these triggers. With it on, "Happy" and "HAPPY!!" both count as "happy", but "unhappy" doesn't. It's off by default.
* **A clearer message for beast packs and backups from a newer version.** If Chat Beast can't open one because a newer version made it, it now tells you which version that was, so you know to update.

### What's changed

* The Triggers tab now shows a single emote or word as "LUL" in chat instead of Emote LUL.
* The docs explain how to use words in triggers, and which beast packs work in which version.

### Versions and beast packs

The version number now tells you what to expect from an update:

* **Right number** (such as 1.1.0 to 1.1.1): mostly fixes and small changes. Both versions can open each other's beast packs.
* **Middle number** (such as 1.1.0 to 1.2.0): new features. The older version may not be able to open beast packs from the newer one.
* **Left number** (such as 1.1.0 to 2.0.0): big changes.

Beast packs and backups from an older version open in a newer one, and the beast behaves as before. If the newer version saves beasts differently, it upgrades the beast when you open it. The pack file itself doesn't change, but the upgraded beast, and packs you export from it, may no longer open in the older version.

### Good to know

* Your existing triggers, beast packs and backups keep working as before. Nothing has to be upgraded for 1.1.0.
* Version 1.0.0 can't open a beast or beast pack that uses the new switch.

**All commits:** [v1.0.0...v1.1.0](https://github.com/3-kids-wearing-a-trenchcoat/chat-beast/compare/v1.0.0...v1.1.0)

## 1.0.0

The first release. The [docs](https://3-kids-wearing-a-trenchcoat.github.io/chat-beast/) show what it can do.
