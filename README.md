# Chat Beast

Chat Beast is an on-stream mascot that a streamer's chat controls together. Channel point redeems, Bits, subs,
raids, donations, and emotes or words in chat send requests for the beast's mood. The streamer chooses what beats what, and how
requests are decided, such as by a vote. The overlay shows the resulting mood. It runs alongside the streamer's existing stream bot
(Mix It Up first) and appears in OBS as a Browser Source.

## Status

> [!NOTE]
> **Ready to use on Windows.** The [quickstart](https://3-kids-wearing-a-trenchcoat.github.io/chat-beast/quickstart/) takes you from
> installing the [newest version](https://github.com/3-kids-wearing-a-trenchcoat/chat-beast/releases/latest) to a beast that reacts to
> your chat.

* **Works:** moods with your own images, triggers in groups that beat each other or vote, the vote meter, sharing a beast as one file, and
  an admin page to set everything up and test it. The overlay was checked in OBS on Linux and Windows.
* **Mix It Up:** the admin page has ready-made files that connect its events to the beast. This was tested with real chat
  messages, and with simulated redeems, cheers, raids, subs, follows and donations. The beast can also run Mix It Up commands
  when its mood changes.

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
