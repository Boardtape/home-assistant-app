# Changelog

All notable changes to the Boardtape app for Home Assistant are recorded here; Home Assistant shows this file when an update is offered. Boardtape's own changes are in [its changelog](https://github.com/Boardtape/boardtape/blob/main/CHANGELOG.md). The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Changed

- The app's page says to press **Install** once and wait for **Start**, how long installing takes, and what happens after a second press: Home Assistant can show **Install** again while the first install is still running, and a second one ends with a message that the install failed although the app is installed. Nothing in the app changes.
- The app's page says that Boardtape needs about 250 to 300 MiB of memory while idle, not about 200 MiB, and that the figure Home Assistant shows for the app can read higher after downloads and imports, because it includes file cache. The server and its PO-token sidecar were measured together; nothing in the app changes.
- The app's page says, under **Backups**, that after Media is restored the library's folders can be read only by their owner. Boardtape and Music Assistant go on working as before, and another app that reads the library might not be able to. Home Assistant's restore does this; nothing in the app changes.

## [0.1.0rc4] - 2026-12-28

The app on Boardtape `0.1.0rc4`, the fourth release candidate for `0.1.0`, for testing on a network you trust. It fixes what testing found in `0.1.0rc3`. Boardtape's own changes are in [its release notes](https://github.com/Boardtape/boardtape/releases/tag/v0.1.0rc4). An update from the `0.1.0rc3` app keeps all its data, and there is nothing to do after it. If you update from `0.1.0rc2` or older, read [Updates](https://github.com/Boardtape/home-assistant-app/blob/main/boardtape/DOCS.md#updates) on the app's page first.

### Known limitations

- **The app is experimental** until its `0.1.0`.
- **Leaving Boardtape through Home Assistant's sidebar loses changes you have not saved, without a question.** Boardtape cannot stop it, and says so at the foot of the window while there is something to save ([Boardtape/boardtape#564](https://github.com/Boardtape/boardtape/issues/564)).
- **Music Assistant 2.11 can list a set twice after you change its title, performer or date.** It keeps the album at its old place beside the new one. Your library is correct, and [Boardtape's README](https://github.com/Boardtape/boardtape/blob/v0.1.0rc4/README.md#the-music-assistant-player) has two ways to clear the old album.
- **A Retry can still queue later steps twice in two rare cases,** found by reading the code and not seen in a running Boardtape ([Boardtape/boardtape#591](https://github.com/Boardtape/boardtape/issues/591)).
- **A subscription can still miss items in two cases:** more than 100 new items in one tab of a channel between two checks, and new items at the bottom of a playlist of more than 5,000.
- **On arm64, such as a Raspberry Pi, the PO-token sidecar runs without its `canvas` library**, which cannot load there, in the sidecar's own upstream image too. It still starts and makes tokens, and a YouTube download on arm64 worked with them in `0.1.0rc1`'s release checks ([Boardtape/boardtape#433](https://github.com/Boardtape/boardtape/issues/433)).

### Fixed

- **Retry** on a failed or cancelled job no longer runs some of the later steps twice, which could leave a set on *processing* for good although it was published.
- In the chapter editor, what a save did, or why it failed, stays in the window under **Save the edit**, also in a long tracklist.
- **Activity** no longer scrolls sideways on a tablet or in a smaller window ([Boardtape/boardtape#575](https://github.com/Boardtape/boardtape/issues/575)). While a download runs, the list shows its percentage alone; the job's page also shows the counts.
- A library or a performer with a long name no longer makes **Archive**, **Ingest** or **Settings** scroll sideways ([Boardtape/boardtape#579](https://github.com/Boardtape/boardtape/issues/579)).

### Changed

- The app is built on Boardtape `0.1.0rc4`. Its PO-token sidecar is the same version, and runs with a newer Deno, 2.9.10.
- The app's description and documentation call Boardtape an *archiver* for live performances. The archive is what it makes.

## [0.1.0rc3] - 2026-12-27

The app on Boardtape `0.1.0rc3`, the third release candidate for `0.1.0`, for testing on a network you trust. It fixes what a review of every screen and a second round of testing found in `0.1.0rc2`. Boardtape's own changes are in [its release notes](https://github.com/Boardtape/boardtape/releases/tag/v0.1.0rc3). An update from the `0.1.0rc2` app keeps all its data. Subscriptions start again from what is listed now: [Updates](https://github.com/Boardtape/home-assistant-app/blob/main/boardtape/DOCS.md#updates) on the app's page says what that means.

### Known limitations

- **The app is experimental** until its `0.1.0`.
- **Leaving Boardtape through Home Assistant's sidebar loses changes you have not saved, without a question.** Boardtape cannot stop it, and says so at the foot of the window while there is something to save ([Boardtape/boardtape#564](https://github.com/Boardtape/boardtape/issues/564)).
- **A subscription can still miss items in two cases:** more than 100 new items in one tab of a channel between two checks, and new items at the bottom of a playlist of more than 5,000.
- **On arm64, such as a Raspberry Pi, the PO-token sidecar runs without its `canvas` library**, which cannot load there, in the sidecar's own upstream image too. It still starts and makes tokens, and a YouTube download on arm64 worked with them in `0.1.0rc1`'s release checks ([Boardtape/boardtape#433](https://github.com/Boardtape/boardtape/issues/433)).

### Added

- A lost password for Boardtape's own port can be reset. Open Boardtape from Home Assistant's sidebar, then **Settings**, **Security**, and choose **Reset a lost password**: it asks for a new password, not the current one. It signs out every browser signed in as you on that port, and your API keys keep working ([Boardtape/boardtape#490](https://github.com/Boardtape/boardtape/issues/490)). The app's page says so, where it said that such a password could not be reset ([Boardtape/boardtape#488](https://github.com/Boardtape/boardtape/issues/488)).
- A page with changes you have not saved says, at the foot of the window, to save them before you leave through Home Assistant's sidebar ([Boardtape/boardtape#564](https://github.com/Boardtape/boardtape/issues/564)).
- The app's page has a link that opens your Home Assistant and offers to add the Boardtape repository, with its address filled in.

### Fixed

- A subscription set to *new items only* no longer misses new recordings, or queues old ones. It now remembers every recording it has seen, so a playlist that adds new items at the bottom gets them, and a deleted or private video no longer makes old recordings queue again ([Boardtape/boardtape#504](https://github.com/Boardtape/boardtape/issues/504)).
- When Home Assistant's session has ended, every screen says so and offers to reload the page, and what you typed stays on screen to copy. The Archive stayed on *Loading the archive.*, and **Save the edit** in the chapter editor did nothing.
- The chapter editor no longer discards what is typed while an edit is being saved, and says what a save did, or why it failed, right under **Save the edit** ([Boardtape/boardtape#512](https://github.com/Boardtape/boardtape/issues/512), [Boardtape/boardtape#530](https://github.com/Boardtape/boardtape/issues/530)). The details form on a set's page asks before a link or the browser's Back loses what was typed ([Boardtape/boardtape#511](https://github.com/Boardtape/boardtape/issues/511)).
- Editing a tracklist that came from a CUE sheet no longer moves its chapters. An edit saved with an earlier version keeps the times it was saved with: make the original tracklist active again on the set's page, and edit that.
- Connecting Music Assistant can be done from the screen alone: the form begins with its three steps, and a player without a library source has a link, **Choose a library source** ([Boardtape/boardtape#534](https://github.com/Boardtape/boardtape/issues/534)).
- Boardtape's texts about the names its own port answers to name this app's option, **Host names for the own port**, and **Settings**, **Sources** no longer tells you to use Docker Compose ([Boardtape/boardtape#544](https://github.com/Boardtape/boardtape/issues/544), [Boardtape/boardtape#523](https://github.com/Boardtape/boardtape/issues/523)).
- On a phone, the screen switcher comes first on every screen, a timecode can be typed in the chapter editor, an iPhone no longer zooms in when you tap a field, and the message of an empty table takes the table's whole width ([Boardtape/boardtape#536](https://github.com/Boardtape/boardtape/issues/536), [Boardtape/boardtape#522](https://github.com/Boardtape/boardtape/issues/522), [Boardtape/boardtape#520](https://github.com/Boardtape/boardtape/issues/520)).
- The app's page and the description of **Boardtape's own port** name the switch that the port's field hides behind: **Show disabled ports**, under **Network**. The steps said to choose a port there, where Home Assistant shows none until the switch is on ([Boardtape/boardtape#517](https://github.com/Boardtape/boardtape/issues/517)).
- The app's page says that each backup of the app also holds the app's image, about 180 MB, because Home Assistant builds the app on your device, and that Boardtape is stopped for that too.
- The app's page names Home Assistant OS as what the app needs. It also offered a supervised installation, which Home Assistant no longer supports and on which the app was never checked.
- A mistyped entry in **Host names for the own port**, such as `homeassistant.local:8099`, `http://homeassistant.local` or `*.local`, no longer stops the app. Home Assistant now refuses such an entry when the options are saved, and an entry that Boardtape would still refuse is left out when the app starts, with a line in the app's **Log** that names the option. The option's description and the app's page say to write the name alone, with no port and no `http://`. ([Boardtape/boardtape#515](https://github.com/Boardtape/boardtape/issues/515)).
- The app's page says to back up **Media** together with the app, and what to do after a restore without it. It said that a restored set could always be published again, which needs the library's folder to be there ([Boardtape/boardtape#516](https://github.com/Boardtape/boardtape/issues/516)).
- The app's page gives Music Assistant 2.11's steps for adding Boardtape's folder, with 2.10's name beside them, and names the button that opens Home Assistant's app store, **Install app** ([Boardtape/boardtape#493](https://github.com/Boardtape/boardtape/issues/493)).

### Changed

- The app is built on Boardtape `0.1.0rc3`.
- While the Archive is empty, it shows the steps that fill it: **Create a library**, **Add a recording** and, as an option, **Connect Music Assistant**. The app's page follows them ([Boardtape/boardtape#533](https://github.com/Boardtape/boardtape/issues/533)).
- **Activity** shows why a job failed and whether a retry can help, names each job's set and library, and counts the failed jobs. **Settings**, **Diagnostics** begins with its verdict and what to do about it, with **Copy the report** under it ([Boardtape/boardtape#531](https://github.com/Boardtape/boardtape/issues/531), [Boardtape/boardtape#535](https://github.com/Boardtape/boardtape/issues/535)).
- A subscription's check reads more of its listing, and so asks YouTube for more: about one request for every 100 items of a playlist, and about 11 for a channel with three tabs.

## [0.1.0rc2] - 2026-12-24

The app on Boardtape `0.1.0rc2`, the second release candidate for `0.1.0`, for testing on a network you trust. It fixes what the `0.1.0rc1` release checks found. Boardtape's own changes are in [its release notes](https://github.com/Boardtape/boardtape/releases/tag/v0.1.0rc2). An update from the `0.1.0rc1` app keeps all its data.

### Known limitations

- **The app is experimental** until its `0.1.0`.
- **On arm64, such as a Raspberry Pi, the PO-token sidecar runs without its `canvas` library**, which cannot load there, in the sidecar's own upstream image too. It still starts and makes tokens, and a YouTube download on arm64 worked with them in `0.1.0rc1`'s release checks ([Boardtape/boardtape#433](https://github.com/Boardtape/boardtape/issues/433)).

### Added

- The app's page says how much more memory Boardtape needs while it processes a recording, which grows with the recording's length: about 240 MiB for ten hours ([Boardtape/boardtape#432](https://github.com/Boardtape/boardtape/issues/432)).

### Fixed

- Music Assistant shows each set's cover. Boardtape now embeds it in the `.m4a` as well as writing the `.jpg` beside it; a set published before this version gets it when it is next published ([Boardtape/boardtape#448](https://github.com/Boardtape/boardtape/issues/448)).
- Signing in works when you also reach another Boardtape under the same host name, such as a Docker Compose install beside the app's own port ([Boardtape/boardtape#446](https://github.com/Boardtape/boardtape/issues/446)).
- Inside Home Assistant, outlined buttons and their text are easier to see, in light and dark themes, and colours follow Home Assistant's theme even when Boardtape cannot read whether it is in dark mode ([Boardtape/boardtape#452](https://github.com/Boardtape/boardtape/issues/452), [#480](https://github.com/Boardtape/boardtape/issues/480), [#482](https://github.com/Boardtape/boardtape/issues/482)).
- On a phone, a table's caption spans its table again ([Boardtape/boardtape#453](https://github.com/Boardtape/boardtape/issues/453)).
- After you restore a backup, a set's page no longer says the source gave no thumbnail. It says the thumbnail went with the downloaded audio, and that downloading the recording again brings it back ([Boardtape/boardtape#451](https://github.com/Boardtape/boardtape/issues/451)).
- A player can be deleted from its page under **Settings**, **Players** ([Boardtape/boardtape#454](https://github.com/Boardtape/boardtape/issues/454)).
- When Boardtape runs out of memory while it processes a recording, the job says so, and about how much a recording that long needs ([Boardtape/boardtape#432](https://github.com/Boardtape/boardtape/issues/432)).

### Changed

- The app is built on Boardtape `0.1.0rc2`.

## [0.1.0rc1] - 2026-12-23

The app on Boardtape `0.1.0rc1`, the release candidate for `0.1.0`, for testing on a network you trust. Boardtape's own changes are in [its release notes](https://github.com/Boardtape/boardtape/releases/tag/v0.1.0rc1). An update from the `0.1.0b1` app keeps all its data.

### Known limitations

- **The app is experimental** until its `0.1.0`.
- **On arm64, such as a Raspberry Pi, the PO-token sidecar runs without its `canvas` library**, which cannot load there, in the sidecar's own upstream image too. It still starts and answers; whether YouTube accepts the tokens it makes without it is being checked in [Boardtape/boardtape#433](https://github.com/Boardtape/boardtape/issues/433).

### Fixed

- After you restore a backup, a set no longer needs **Download again** before you can change it: Boardtape downloads it again by itself the first time a change needs it ([Boardtape/boardtape#399](https://github.com/Boardtape/boardtape/issues/399)).

### Changed

- The app is built on Boardtape `0.1.0rc1`.
- The documentation page covers subscriptions, where Boardtape keeps the audio it downloaded, correcting details in Boardtape rather than in Music Assistant, what it means to trust Boardtape inside Home Assistant, and where to look up an error code.
- The licences of the libraries that the PO-token sidecar's `canvas` package bundles now name each file's exact release, its notices, its source and the recipe that built it, on amd64 and arm64. The app's licence folder says how to build the app on your own Home Assistant with a modified library in place of a bundled one ([Boardtape/boardtape#383](https://github.com/Boardtape/boardtape/issues/383)).
- The licences in the app now include those of the code compiled into the sidecar's `quickjs-wasi` package: wasi-libc and LLVM's compiler-rt and libc++, from wasi-sdk 32; Mbed TLS 4.0.0 and TF-PSA-Crypto 1.0.0, with Project Everest's Curve25519; and ada 3.4.3. The licence check fails when the sidecar brings another `quickjs-wasi`, until its record is brought up to date.

### Internal

- `scripts/canvas_inventory.py` rebuilds the records and notices of the libraries that the sidecar's `canvas` bundles when the sidecar changes. A person runs it by hand; it downloads the source archives into a folder outside the repository, and neither CI nor the app's build runs it. The licence folder's README says how.
- librsvg's lock file in the licence folder is kept as `Cargo.lock.txt`, so that GitHub's dependency graph and Dependabot no longer read it as a Rust project of this repository. The licence check fails on a notice with a manifest's name.

## [0.1.0b1] - 2026-12-22

The first version of the app to try: Boardtape `0.1.0b1`, a beta, inside Home Assistant, for testing on a network you trust. Boardtape's own changes are in [its release notes](https://github.com/Boardtape/boardtape/releases/tag/v0.1.0b1).

### If you installed the 0.1.0a3 app

This update keeps none of its data: Boardtape `0.1.0b1` cannot open a database that an alpha wrote. After the update, Boardtape stops when it starts, says that its database is from an alpha, and changes nothing. To go on:

1. Before you update, take a Home Assistant backup that includes the Boardtape app. Only the `0.1.0a3` app can restore it.
2. Uninstall the app, which deletes its data, then install it again and set it up as new.
3. To use the same library folder, remove its marker file, `.boardtape-library`, at the top of the folder (`/media/boardtape`, unless you chose a folder inside it), once, before you create the library. It is a hidden file; the Samba share app's `media` share reaches it. Your recordings stay where they are.

### Known limitations

- **After you restore a backup, a set may need Download again before you can change it.** The backup leaves out the audio Boardtape downloaded, so the first change to a restored set, such as a new performer, fails until you choose **Download again** on its page in Boardtape. Boardtape is to download it again by itself once [Boardtape/boardtape#399](https://github.com/Boardtape/boardtape/issues/399) is done.
- **The app is experimental** until [Boardtape/boardtape#383](https://github.com/Boardtape/boardtape/issues/383) is settled.

### Added

- The Boardtape app: Boardtape inside Home Assistant, in the sidebar, signed in through Home Assistant, built on your machine from Boardtape's published image.
- The library in Home Assistant's media folder, in `/media/boardtape`, which the app prepares at every start, so Music Assistant and Home Assistant's media browser can read it.
- Imports from Home Assistant's `share` folder, read-only.
- The PO-token provider that YouTube downloads need, inside the app: nothing to install, no address to enter.
- Boardtape's data in Home Assistant's backups. The app stops while a backup is taken, so the database is never caught half-written.
- Options for Boardtape's own port, off by default, and the host names it answers.
- A documentation page with no images, so nothing in the Documentation tab is broken.

### Security

- The container starts as root only to prepare `/data` and `/media/boardtape`. Boardtape and the PO-token provider then run as their own users with no capabilities and no new privileges, and the provider listens on the container's loopback only.

### Internal

- The repository's licence files, agent instructions, pull request template, code owners and CI (lint, REUSE, zizmor, actionlint and the DCO sign-off check).
- CI builds the image on amd64 and arm64 and runs the entrypoint's tests and the licence check in it.
