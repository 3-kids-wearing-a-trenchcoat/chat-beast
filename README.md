# Chat Beast

Chat Beast is an on-stream mascot that a streamer's chat controls together. Channel point redeems, Bits, subs,
raids, donations and emotes in chat send requests for the beast's mood, and a decision mode the streamer chooses
(instantly, by vote, …) turns them into the mood the overlay shows. It runs alongside the streamer's existing stream bot (Mix It Up first) and appears in OBS as a Browser
Source.

## Status

> [!WARNING]
> **Not usable on stream yet.** The first version works with fake events only, not with a real stream bot. See the [roadmap](dev-docs/roadmap.md) for what's planned.

## Documentation

* **For streamers:** [`docs/`](docs/index.md), built into a site with MkDocs.
* **For developers:** [`dev-docs/`](dev-docs/README.md): architecture, decisions, roadmap and
  [development setup](dev-docs/development-setup.md).

## Development quick start

```bash
conda env create -f environment.yml
conda activate chat-beast
pip install --no-build-isolation --no-deps -e .
chat-beast
```

## License

[MIT](LICENSE)
