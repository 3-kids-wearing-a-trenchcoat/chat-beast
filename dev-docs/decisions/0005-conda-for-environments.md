# 0005. Conda for environments

**Status:** Accepted (2026-12-17).

## Context

The project needs a reproducible Python environment for development, tests and the docs. The options were uv, which
manages Python versions, virtual environments and a lockfile, and Conda, which the developer prefers and already
uses for other projects.

## Decision

1. **The development environment is a Conda environment**, `chat-beast`, defined in `environment.yml` at the
   repository root.
2. **Packages come from conda-forge.** Packages that aren't on conda-forge, or that are only used for the docs, go
   in the file's `pip:` section.
3. **Versions are pinned in `environment.yml`** where reproducibility matters.

Rejected:

* **uv:** faster, with a true lockfile, but the developer prefers Conda.

## Consequences

* There's no lockfile: reproducibility relies on the versions pinned in `environment.yml`.
* Setting up is `conda env create -f environment.yml`; see [Development setup](../development-setup.md).
