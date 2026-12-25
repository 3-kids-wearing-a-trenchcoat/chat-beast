# Chat Beast

Chat Beast is an on-stream mascot that a streamer's chat controls together. Channel point redeems, Bits, subs,
raids, donations and emotes in chat send requests for the beast's mood, and a decision mode the streamer chooses
(instant or vote) turns them into the mood the overlay shows. It runs alongside the streamer's existing stream bot
(Mix It Up first) and appears in OBS as a Browser Source.

## Status

> [!WARNING]
> **In development.** There's no installer or setup guide yet, so for now it only runs from source.

* **Works:** moods with your own images, triggers, the instant and vote modes, the vote meter, and an admin page to set
  everything up and test it. The overlay was checked in OBS on Linux and Windows.
* **Partly works:** Mix It Up can send events to the beast, but its web requests have to be made by hand. This was tested
  with real chat messages, and with simulated redeems, cheers, raids, subs, follows and donations.
* **Doesn't exist yet:** telling the bot when the mood changes, sharing a beast as one file, and a Windows build.

What's planned is in the [roadmap](dev-docs/roadmap.md).

## Documentation

* **For streamers:** the [documentation site](https://3-kids-wearing-a-trenchcoat.github.io/chat-beast/), built from
  [`docs/`](docs/index.md).
* **For developers:** [`dev-docs/`](dev-docs/README.md): architecture, decisions, roadmap and
  [development setup](dev-docs/development-setup.md).

## Development quick start

```bash
conda env create -f environment.yml
conda activate chat-beast
pip install --no-build-isolation --no-deps -e .
chat-beast
```

Then open <http://localhost:8420/admin> to see the sample beast and try it out.

## License

[MIT](LICENSE)
