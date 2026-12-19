# Chat Beast developer docs

These pages are for people developing Chat Beast. Docs for streamers who use it are in [`docs/`](../docs/index.md),
which is built into the documentation site; this folder isn't part of the site.

The docs describe **intended** behavior. Where code doesn't match them, that's a bug.

## Pages

* [Architecture](architecture.md): what Chat Beast is responsible for, the core pipeline and the guiding
  principles.
* [Standard events](standard-events.md): the event format every bot integration translates to, and the plugin
  model.
* [Mix It Up integration](mix-it-up-integration.md): the first bot integration.
* [Roadmap](roadmap.md): the starter feature set, what's deferred, open questions and risks.
* [Development setup](development-setup.md): the Conda environment and building the docs.
* [Decisions](decisions/README.md): the design decisions made so far, and the reasoning behind them.

## Implementation status

Pages describing behavior start with an alert giving their implementation status:

> [!NOTE]
> **Implemented.** The behavior described exists in code.

> [!IMPORTANT]
> **Partially implemented.** Some of the behavior described exists in code; the alert says what's missing.

> [!WARNING]
> **Not yet implemented.** This describes planned behavior that doesn't exist in code yet.

| Component | Status |
|---|---|
| Standard event intake | Not yet implemented |
| Triggers and behaviors | Partially implemented: emote and redeem triggers that send requests, in the core |
| Moods (the first trait) | Partially implemented: in the core, not yet shown |
| Decision modes (instant, vote) and overrides | Partially implemented: instant mode |
| Layers and images | Partially implemented: image rules, in the core |
| Overlay (beast, vote meter) | Not yet implemented |
| Admin GUI | Not yet implemented |
| Mix It Up integration | Not yet implemented |
| Beast packs | Not yet implemented |
