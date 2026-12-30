# Development setup

> [!NOTE]
> **Implemented.** Everything on this page works.

## Requirements

* [Conda](https://docs.conda.io/) (Miniconda, Miniforge or Anaconda)
* Git

## Setting up

1. Create the Conda environment from `environment.yml`:
   ```bash
   conda env create -f environment.yml
   ```
2. Activate it:
   ```bash
   conda activate chat-beast
   ```
3. Install Chat Beast itself, from the repository root, so that changes to the code take effect at once:
   ```bash
   pip install --no-build-isolation --no-deps -e .
   ```

4. Download the headless Chromium used by the browser tests:
   ```bash
   playwright install chromium --only-shell
   ```

After `environment.yml` changes, update the environment with `conda env update -f environment.yml --prune`.

## Running Chat Beast

```bash
chat-beast                                  # the beast in your app data folder; at first, a copy of the sample
chat-beast --beast path/to/folder           # another beast
chat-beast --port 9000                      # another port, just this time
```

With `--beast`, the app settings (`settings.json`) and the backups are saved in that folder too.

The overlay is at <http://localhost:8420/beast>, and the admin GUI at <http://localhost:8420/admin>. The dummy bot sends
it fake events, one at a time or as scenarios:

```bash
python tools/dummy_bot.py event kind=redeem user=Ann "reward=Make it angry"
python tools/dummy_bot.py emote-spam --chatters 20 --seconds 30
python tools/dummy_bot.py --help            # all scenarios
```

To click buttons instead, run the dummy bot's control panel next to Chat Beast and open <http://localhost:8421>:

```bash
python tools/dummy_panel.py
```

The sample beast is in `src/chat_beast/config/sample/`. Your own copy isn't updated when it changes. To try the
latest sample:

```bash
python tools/try_sample.py
```

It runs a fresh copy of the sample each time, because the admin GUI saves changes to the beast's folder. Stop it with
Ctrl+C, which deletes the copy and any changes you made to it.

## Building the docs

The streamer docs in `docs/` are built into a site with MkDocs and the Material theme (`mkdocs.yml`). With the
environment active, from the repository root:

```bash
mkdocs serve           # live preview at http://127.0.0.1:8000/chat-beast/
mkdocs build --strict  # build into site/, failing on any warning
```

Pushing a change to the docs on `main` publishes the site at <https://3-kids-wearing-a-trenchcoat.github.io/chat-beast/>
([ADR 0031](decisions/0031-the-streamer-docs-are-published-by-github-actions.md)). If the strict build fails, the last
good version stays online; the reason is on the repository's Actions tab.

The developer docs in `dev-docs/` aren't part of the site; GitHub and PyCharm display them as they are.

## Branches and releases

Work happens on `dev`. `main` only changes through pull requests, and merging one that changes the program releases a version
([ADR 0047](decisions/0047-merging-into-main-releases-a-version.md)):

1. On `dev`, raise `__version__` in `src/chat_beast/__init__.py` ([which number?](#version-numbers)), and commit it.
2. Add a section for the new version at the top of `CHANGELOG.md`, and commit it
   ([ADR 0061](decisions/0061-release-notes-come-from-the-changelog.md)). It becomes the release notes: a brief list for streamers under
   **What's new** and **What's changed**, anything to watch out for under **Good to know**, and a link to all commits, as in the sections
   before it.
3. Open a pull request from `dev` into `main`. GitHub runs the tests on Windows and, if the
   program changed, builds the installer.
4. Try that installer: on the pull request's **Checks** tab, open **Release** and download **installer** under **Artifacts**.
   If the release changes what beast packs contain, [keep a pack](#keeping-a-pack-for-the-tests) as well.
5. Merge it. The version then appears on the Releases page, with the installer, a tag and the section from the changelog.

`python tools/check_release.py` says beforehand whether merging would release a version, whether its number is right, and what its release
notes will be. It compares the program with the newest version tag, so run `git fetch --tags` first. The workflow is
`.github/workflows/release.yml`.

### Version numbers

The number is chosen when a release is prepared, by looking at everything that changed since the last one:

| Raise | When | Example |
|---|---|---|
| The right number | Mostly fixes and small changes | 1.0.0 → 1.0.1 |
| The middle number | Significant new features, but the program otherwise stays basically the same | 1.0.1 → 1.1.0 |
| The left number | Big changes | 1.1.0 → 2.0.0 |

The numbers to the right of the raised one go back to 0.

**Raise at least the middle number if the last version can't open everything that the new one saves,** however small the change is.
Streamers share beast packs, and "this pack needs 1.1 or newer" is easy to explain. An example is a new setting in `beast.json`, since
older versions refuse settings they don't know.

### Keeping a pack for the tests

The tests restore packs that released versions made, to notice when a change breaks them
([ADR 0060](decisions/0060-every-older-pack-opens-in-every-newer-version.md)). For a release that changes what packs contain:

1. Copy the sample beast's folder, `src/chat_beast/config/sample`, to a temporary one, and run the version to be released with it:
   `chat-beast --beast FOLDER`. `__version__` has to be raised already.
2. Import the newest pack in `tests/config/old_packs`. In the Commands tab, choose a command for its rule, which
   `python tools/dummy_mix_it_up.py` can provide.
3. Use every new setting, with values other than the defaults.
4. In the Backup & share tab, click **Start a new beast**. This backs up the beast.
5. Copy the newest file in the `Backups` folder to `tests/config/old_packs`, named after the version, such as `1.1.0.beastpack`.

A backup is used instead of an export because it also has the ids of commands.

## Building the Windows installer

On Windows, with the environment active and [Inno Setup](https://jrsoftware.org/isinfo.php) 6 installed (GitHub uses 6.7.1):

```bash
python tools/build_windows.py
```

The installer appears in `dist/`. The script builds the program with PyInstaller, checks that it starts, collects the licenses of
the libraries inside it, and runs Inno Setup with `packaging/windows/installer.iss`.

* **To install without the wizard,** such as for tests: `ChatBeastSetup-1.0.0.exe /VERYSILENT /SavedIn="C:\some\folder"`.
* **The program's icon** is drawn in `packaging/windows/icon.svg`. The program uses `src/chat_beast/icon.ico`, made from it in
  the sizes 16 to 256.

## Testing

The rules, from [ADR 0013](decisions/0013-test-every-behavior-mostly-with-fast-tests.md):

* New behavior comes with tests in the same commit, and a bug fix starts with a test that fails because of the bug.
* All tests, `ruff` and `mypy` pass before a commit. The slower browser tests can be skipped while working, but not
  before committing.
* Tests never need the internet, a real bot or Windows, and they wait for a result rather than a fixed time.

```bash
pytest                              # all tests, including the import rules
pytest -m 'not browser'             # without the slower browser tests
ruff check . && ruff format --check .
mypy
```

## Testing tools

From [ADR 0004](decisions/0004-python-stack.md):

* **Playwright with Chromium**, to load the overlay and admin pages headlessly and take screenshots. OBS's
  Browser Source is Chromium, so this matches what streamers see.
* **The dummy bot** (`tools/dummy_bot.py`) and its control panel (`tools/dummy_panel.py`), to send fake events to the
  event intake.
* **The dummy Mix It Up** (`tools/dummy_mix_it_up.py`), to try the Commands tab without Windows. It listens where Mix It Up's
  Developer API would, and prints each command that is run with the values it gets. The automated tests use it too, on another
  port: `chat-beast --mix-it-up ADDRESS` says where to find it.
* **The screenshot script** (`tools/take_screenshots.py`), to take the pictures of the admin page in `docs/images/quickstart/`
  again after a change to how it looks. The pictures of OBS, Mix It Up and the installer there are taken by hand: crop them
  tightly, and cover names of accounts and users.
* **OBS Studio**, for checks in the real environment ([below](#checking-the-overlay-in-obs)). On Arch, the repository
  package (`obs-studio`) includes Browser Source.

## Checking the overlay in OBS

Add `http://localhost:8420/beast` as a Browser Source, as large as the canvas (such as 1920 x 1080), above a brightly
colored source that shows whether the overlay is transparent.

Scripts can do this too, and take screenshots, through OBS's built-in obs-websocket server (**Tools → WebSocket Server
Settings**). It accepts connections from the whole network, so keep its password on, and turn it off afterward.

**If the source stays blank,** look in OBS's log for `Cannot create EGLImage`. OBS then can't show what its browser drew
with the graphics card, whatever the page is. Turn off **Settings → Advanced → Sources → Enable Browser Source Hardware
Acceleration** and restart OBS. This happened on Arch with OBS 33.0.3, CEF 158 (OBS was built for 156), Mesa 26.3.3 and an
AMD graphics card on Wayland. The exact cause isn't known.

## Testing with Mix It Up

Mix It Up is Windows-only, so end-to-end tests run in a Windows VM (e.g. with virt-manager), or on a Windows machine.
The beast binds to localhost only, so run it inside the VM as well, from a Conda environment set up as above.

* **Mix It Up needs a login** to a streaming platform before it opens.
* **Sending events to the beast:** import a file from the admin GUI's Setup tab into an event command
  ([Mix It Up integration](mix-it-up-integration.md#inbound-mix-it-up-to-the-beast)). The command's test button sends sample
  values you can edit, so raids, Bits and redeems don't need a live stream.
* **From scripts:** turn on the Developer API in Mix It Up's Services page. It can run a command with any special
  identifiers, such as a made-up chat message, without posting in chat. With OpenSSH turned on in Windows, all of this can
  be run from the host.
* **If Windows crashes in `viogpudo.sys`,** the VM's virtio display driver is at fault. Switch the VM's display to VGA.
