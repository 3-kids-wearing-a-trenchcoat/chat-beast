# 0061. Release notes come from the changelog

**Status:** Accepted (2026-12-30). Amends [ADR 0047](0047-merging-into-main-releases-a-version.md).

## Context

GitHub wrote the release notes by itself, as a list of the merged pull requests. Each release is one pull request from `dev`, so the
list had a single line, "Release Chat Beast 1.1.0", which doesn't tell a streamer what's new.

## Decision

1. **`CHANGELOG.md` has a section for each version,** with a brief list of what's new and what changed. It's written for streamers.
2. **The section is written on `dev` when a release is prepared,** and can be read in the pull request before merging.
3. **Merging publishes it as the release notes,** in place of GitHub's list.
4. **A pull request that releases a version without a section fails,** like one that doesn't raise the version number.

Rejected:

* **Using the pull request's description:** no new file, but it's written for developers, and nothing notices if it says too little.
* **Editing the notes after each release:** nothing to build, but the one-line version is public at first, and it depends on someone
  remembering.

## Consequences

* One more file to keep up to date.
* The check only sees that a section exists, not whether it's complete.
* Correcting the notes of a published version takes two steps: in the changelog, and on the Releases page.
