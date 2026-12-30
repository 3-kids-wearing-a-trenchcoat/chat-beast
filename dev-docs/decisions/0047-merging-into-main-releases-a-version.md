# 0047. Merging into main releases a version

**Status:** Accepted (2026-12-26). Amended by [ADR 0061](0061-release-notes-come-from-the-changelog.md).

## Context

The Windows installer ([ADR 0044](0044-windows-gets-an-installer.md)) has to be built on Windows and offered for download. So far,
all work went straight to `main`, which has no versions. The streamer docs are published whenever they change on `main`
([ADR 0031](0031-the-streamer-docs-are-published-by-github-actions.md)).

## Decision

1. **Work in progress goes to a `dev` branch.** `main` only changes through pull requests. Pushing to `dev` publishes nothing.
2. **A pull request into `main` runs the tests on Windows and builds the installer,** which can be downloaded and tried before
   merging.
3. **Merging a change to the program publishes a version** on GitHub's Releases page, with the installer and a version number.
   Nothing is published if the tests or the build fail. Changes to only the docs or the tests don't make a version.
4. **The version number is raised by hand on `dev`,** because it depends on what changed. A pull request that changes the program
   but not the number fails.
5. **One script builds the installer,** on GitHub and in the Windows VM.
6. **The admin GUI shows the version,** with a link to the downloads. It doesn't look for updates itself.
7. **The installer isn't signed at first.**

Rejected:

* **Building in the Windows VM and uploading by hand:** nothing to set up, but every version is manual work, and steps get
  forgotten.
* **Releasing when a commit gets a version tag:** a second step after the merge that means the same thing.
* **Preparing a draft that's published by hand:** a last look, but the installer can already be tried in the pull request.
* **Looking for updates automatically:** contacts GitHub from every streamer's computer, so it needs a decision of its own.

## Consequences

* The newest commit on `main` that changed the program is what streamers have, and the published docs match it.
* Every version is built the same way, from published code.
* Windows can warn about an unknown publisher, which the streamer docs have to explain. The SignPath Foundation offers free
  signing for open-source projects, which can be looked into after the first version.
