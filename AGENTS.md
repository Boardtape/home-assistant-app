# Instructions for agents working on the Boardtape Home Assistant app

This repository holds the Boardtape app for Home Assistant: what a Home Assistant user adds by this repository's address (PRD-0001 PD-14). Boardtape itself, its plans, its decisions and its issues live in [`Boardtape/boardtape`](https://github.com/Boardtape/boardtape).

**Read [`Boardtape/boardtape`'s `AGENTS.md`](https://github.com/Boardtape/boardtape/blob/main/AGENTS.md) first. Everything in it applies here**: who writes what, what only a person may do, how a decision is recorded, the rules for every change, and the writing rules. This file adds only what is particular to this repository.

## What decides how the app works

- [ADR-0030](https://github.com/Boardtape/boardtape/blob/main/docs/adr/0030-home-assistant-app-runtime.md): how the app runs. A root entrypoint prepares `/data` and `/media/boardtape`, then runs the server as user 1000 with no capabilities; the PO-token sidecar runs inside the app on `127.0.0.1:4416`; the app ships the sidecar's licences.
- [ADR-0023](https://github.com/Boardtape/boardtape/blob/main/docs/adr/0023-serving-inside-home-assistant.md) and [ADR-0029](https://github.com/Boardtape/boardtape/blob/main/docs/adr/0029-ingress-prefix-header.md): serving inside Home Assistant, and the minimum Home Assistant release (2026.12.0).
- [ADR-0005](https://github.com/Boardtape/boardtape/blob/main/docs/adr/0005-ytdlp-lifecycle.md): every image is pinned by digest, and the sidecar's major version matches the PO-token plugin's.
- The plan's work package 7.9, in [`docs/plans/phase1-implementation-plan.md`](https://github.com/Boardtape/boardtape/blob/main/docs/plans/phase1-implementation-plan.md).

A change to any of these is made in `Boardtape/boardtape`, never worked around here.

## Rules particular to this repository

- **Issues live in `Boardtape/boardtape`.** This repository has issues turned off. A pull request here names an issue in full: `Closes Boardtape/boardtape#320`. GitHub reads "does not close #N" as a closing keyword too, so never write it.
- **Nothing here publishes anything.** The app is built on the user's device from this repository's `Dockerfile`, `FROM` Boardtape's published image by digest. No workflow here pushes an image, a tag or a release. Changing that is the product owner's decision.
- **The tests start containers with no network.** Building the image pulls the pinned images; a test then runs it with `--network none`, and never reaches YouTube, 1001tracklists or any other outside service.
- **A change that Boardtape's users notice** gets a line under *Unreleased* in `boardtape/CHANGELOG.md`, which Home Assistant shows when an update is offered, and, if it changes the server's behaviour, in `Boardtape/boardtape`'s.
- **The pages Home Assistant shows** (`boardtape/DOCS.md`, `README.md`, `CHANGELOG.md`) carry no images and only absolute `https` links: Home Assistant renders them without the repository's files ([Boardtape/boardtape#266](https://github.com/Boardtape/boardtape/issues/266)). `scripts/check_docs.py` checks it.
- **The app's version is the Boardtape release it is built on.** `version` in `boardtape/config.yaml` equals the tag of `BOARDTAPE_IMAGE` in `boardtape/Dockerfile`, and `BGUTIL_IMAGE` equals `BGUTIL_IMAGE_TAG` in that Boardtape commit's `deploy/versions.env`. `scripts/check_pins.py` checks both. Move them together.
- **The entrypoint runs as root.** Any change to `boardtape/rootfs/usr/local/bin/boardtape-app-entry` keeps to ADR-0030 decisions 2 to 8, and `tests/test_entrypoint.py` covers it.
- **Licences.** Every file carries an SPDX header, or an entry in `REUSE.toml`. This repository is AGPL-3.0-or-later.

## Commands

uv is pinned (`required-version` in `pyproject.toml`). With another uv version every `uv` command fails; run it as `uvx --from 'uv==0.13.12' uv ...`.

```bash
uv lock --check
uv sync
uv run ruff check && uv run ruff format --check
uv run reuse lint
uv run zizmor --offline --min-severity medium .github
python3 scripts/check_docs.py
python3 scripts/check_pins.py
uv run pytest tests/test_scripts.py
docker build -t boardtape-app:dev boardtape
docker run --rm --network none --entrypoint python -v "$PWD/scripts:/check:ro" boardtape-app:dev -I /check/check_licences.py
BOARDTAPE_APP_IMAGE=boardtape-app:dev uv run pytest tests/test_entrypoint.py
```

`tests/test_entrypoint.py` is skipped without `BOARDTAPE_APP_IMAGE`. CI runs it on amd64 and arm64.
