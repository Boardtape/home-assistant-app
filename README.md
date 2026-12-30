<!--
SPDX-FileCopyrightText: 2026 The Boardtape contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Boardtape for Home Assistant

The [Boardtape](https://github.com/Boardtape/boardtape) app for Home Assistant. Boardtape is an open-source archiver for live performances: it downloads recordings, attaches tracklists and publishes chaptered files to Home Assistant's media folder, where Music Assistant can play them.

**A release candidate, for testing.** The app is built on Boardtape `0.1.0rc4`, a release candidate: for testing on a network you trust, not yet for real use. It is marked *experimental* until its `0.1.0`. An update from the `0.1.0a3` app keeps none of its data: the [Documentation](boardtape/DOCS.md#updates) says what to do.

<p align="center">
  <a href="https://youtu.be/LSBeLxMiSS8"><img src="docs/assets/watch-video.jpg" width="640" alt="Watch the app's video on YouTube. The words &quot;Best seat in the house.&quot; beside a pixel-art living room with a turntable, below a screen that shows a concert."></a>
</p>
<p align="center">
  <a href="https://youtu.be/LSBeLxMiSS8">Watch the 85-second video on YouTube</a>
</p>

The app's page for Home Assistant users, with how to install and use it, is [`boardtape/DOCS.md`](boardtape/DOCS.md): Home Assistant shows it in the app's Documentation tab.

**Reporting a problem.** This repository has no issues of its own. Report a problem with the app in [Boardtape's issues](https://github.com/Boardtape/boardtape/issues/new/choose), and say that you use the Home Assistant app, and which version. Ask questions in Boardtape's [Discussions](https://github.com/Boardtape/boardtape/discussions). Never report a security problem in an issue: the [security policy](https://github.com/Boardtape/boardtape/blob/main/SECURITY.md) says how to report one privately.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/home-assistant-archive-dark.png">
    <img src="docs/assets/home-assistant-archive-light.png" alt="Boardtape open inside Home Assistant: the sidebar on the left, and the Archive with three published live sets.">
  </picture>
</p>

## Install

<p align="center">
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FBoardtape%2Fhome-assistant-app"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Open your Home Assistant and add the Boardtape app repository"></a>
</p>

The button opens your own Home Assistant and offers to add this repository. Then find **Boardtape** in the app store, install it and start it. To add the repository by hand instead, follow [Install](boardtape/DOCS.md#install). A [77-second video](https://youtu.be/73uaAzGUvbw) shows each step.

Once Music Assistant reads the media folder, a live set with a tracklist is an album there, with one track for each entry. [Listen in Music Assistant](boardtape/DOCS.md#listen-in-music-assistant) says how to set it up, and an [89-second video](https://youtu.be/RV8z5QExS2k) shows it:

<p align="center">
  <img src="docs/assets/music-assistant-album.png" width="560" alt="Harbor Lights After-Hours Set as an album in Music Assistant: its cover, a Play button and ten tracks with their lengths. Tracks by other artists name them.">
</p>

## What is here

| Path | Contents |
|---|---|
| `repository.yaml` | What Home Assistant shows for this repository |
| `boardtape/config.yaml` | The app's configuration: Ingress, the folders it maps, backups, options |
| `boardtape/Dockerfile` | The app's image, `FROM` Boardtape's published image by digest, with the PO-token sidecar's image, also by digest |
| `boardtape/rootfs/` | The entrypoint, which prepares the folders as root and then runs Boardtape without root ([ADR-0030](https://github.com/Boardtape/boardtape/blob/main/docs/adr/0030-home-assistant-app-runtime.md)), and the options launcher |
| `boardtape/licenses/` | The sidecar's licences, which the app ships |
| `boardtape/DOCS.md`, `README.md`, `CHANGELOG.md`, `translations/` | What Home Assistant shows |
| `docs/assets/` | The pictures on this page |
| `scripts/` | The licence, pin and documentation checks, and `make-dev-app.sh` |
| `tests/` | The entrypoint's tests, which run the built image, and the scripts' tests |

## Checking the app against an unpublished Boardtape

Home Assistant builds the app on the user's machine from `boardtape/Dockerfile`, which names a published Boardtape image. To check the app against a Boardtape commit that has no published image, such as `main` before a release, `scripts/make-dev-app.sh` makes a local app folder for a development machine running Home Assistant OS. It builds Boardtape from a checkout and the app's stage on top of it, in one build on that machine, and adds the browser tests' stand-in source. It publishes nothing:

```bash
sh scripts/make-dev-app.sh ~/Developer/boardtape /tmp/boardtape_dev
```

Copy the folder to the machine's `/local_apps` and install **Boardtape dev** from **Local apps**. With `--published`, it uses the published image the app is built on instead, which is how an update from it to a newer Boardtape is checked.

## Contributing

Issues, plans and decisions live in [`Boardtape/boardtape`](https://github.com/Boardtape/boardtape). Its [CONTRIBUTING.md](https://github.com/Boardtape/boardtape/blob/main/CONTRIBUTING.md) applies here, sign-offs and Conventional Commits included. Agents start with [AGENTS.md](AGENTS.md).

## Licence

AGPL-3.0-or-later, as Boardtape. See [LICENSE](LICENSE). The app's icon and logo are Boardtape's, from [boardtape.org](https://github.com/Boardtape/boardtape.org), under the MIT licence. The PO-token sidecar the app carries, and what it brings, are under their own licences: see [`boardtape/licenses/`](boardtape/licenses/README.md).
