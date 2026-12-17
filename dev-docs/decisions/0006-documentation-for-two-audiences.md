# 0006. Documentation for two audiences: a streamer site and developer docs

**Status:** Accepted (2026-12-17).

## Context

Chat Beast's docs have two audiences: streamers, who install and set it up, and developers. Streamers need
setup guides and references for the event URLs and configuration; they don't need decision records or the details
of how bots' events are normalized.

The design was first written as a single design document, `docs/design.md`. Another of the developer's projects
organizes its docs by the [Diátaxis](https://diataxis.fr/) framework with ADRs, built into a site with
MkDocs and the Material theme.

## Decision

1. **Two folders, one per audience:**
    * `docs/` holds the streamer docs, built into a site with **MkDocs and the Material theme** (`mkdocs.yml`).
    * `dev-docs/` holds the developer docs as plain Markdown, displayed by GitHub and PyCharm, outside the site.
2. **The design document is split** into developer pages (architecture, standard events, the Mix It Up
   integration, the roadmap) and ADRs, and removed, so there's one source of truth.
3. **Decisions are recorded as ADRs** in `dev-docs/decisions/`, unedited once accepted except for their status.
4. **Streamer pages are written when their feature works**, not ahead of it. The roadmap lists the planned ones.
5. **Lighter than that project:** one implementation-status alert per page rather than per section, no per-module API
   reference, no math support.
6. **American spelling**, GitHub-flavored Markdown with GitHub alerts (`> [!NOTE]`) and Mermaid diagrams.

Rejected:

* **One site with the developer pages left out of it:** the folder wouldn't show which pages are published, and
  links from published pages to unpublished ones break.
* **One site with a "Development" section:** decision records and internals aren't relevant to streamers.
* **Keeping the single design document:** it would drift from the other pages, with two places describing the
  system.
* **Placeholder streamer pages for planned features:** they'd describe a GUI that doesn't exist yet, and be wrong.

## Consequences

* The streamer site starts small (a home page and a glossary).
* Developer docs have no site search, which doesn't matter at this size.
* Some topics are split across the two folders, e.g. the event URL format (streamers) and normalization
  (developers).
