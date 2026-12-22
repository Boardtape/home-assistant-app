# Changelog

All notable changes to the Boardtape app for Home Assistant are recorded here; Home Assistant shows this file when an update is offered. Boardtape's own changes are in [its changelog](https://github.com/Boardtape/boardtape/blob/main/CHANGELOG.md). The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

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
