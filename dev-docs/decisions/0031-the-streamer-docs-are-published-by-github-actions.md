# 0031. The streamer docs are published by GitHub Actions

**Status:** Accepted (2026-12-25).

## Context

The streamer docs are built into a site ([ADR 0006](0006-documentation-for-two-audiences.md)), but it wasn't published
anywhere. The repository is now public on GitHub, which hosts sites for public repositories for free (GitHub Pages).

## Decision

1. **The site is on GitHub Pages,** at <https://3-kids-wearing-a-trenchcoat.github.io/chat-beast/>.
2. **A GitHub Actions workflow publishes it** (`.github/workflows/docs.yml`) whenever a push to `main` changes the docs or
   how they're built. It can also be started by hand.
3. **The build is strict,** so a broken link stops the update, and the last good version stays online.
4. **The docs packages' versions stay in `environment.yml`,** and the workflow reads them from there.

Rejected:

* **Publishing by hand** with `mkdocs gh-deploy`: no workflow to maintain, but it's easy to forget, and the built site would
  be kept in a second branch.

## Consequences

* The site shows what's on `main`, so docs for a feature must not be pushed before the feature.
* The workflow only recognizes docs packages pinned with `==`, and installs every package pinned that way.
* The workflow depends on GitHub's own actions, whose major versions need an update now and then.
