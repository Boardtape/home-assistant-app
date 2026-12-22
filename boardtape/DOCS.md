# Boardtape for Home Assistant

Boardtape is an open-source archive for live performances: DJ sets, concerts and festival streams. It downloads a recording, attaches its tracklist, and publishes a chaptered file to Home Assistant's media folder, where Music Assistant and Home Assistant's media browser can play it.

This page is for Home Assistant users. Boardtape's own documentation is in [its repository](https://github.com/Boardtape/boardtape).

## What you need

- Home Assistant 2026.12.0 or later, on Home Assistant OS or a supervised installation.
- A 64-bit machine: amd64 (x86-64) or arm64 (aarch64), such as a Raspberry Pi 4 or 5.
- About 200 MiB of memory while Boardtape is idle, and room in your media folder for the recordings.
- [Music Assistant](https://www.music-assistant.io/), version 2.10 or later, if you want to listen to your sets there.

## Install

1. In Home Assistant, open **Settings**, **Apps**, **App store**.
2. Open the menu at the top right, **Repositories**, and add `https://github.com/Boardtape/home-assistant-app`.
3. Find **Boardtape** in the store and **Install** it. Home Assistant builds it on your machine from Boardtape's published image; that takes a minute or two.
4. **Start** it, and turn on **Show in sidebar**.

Open **Boardtape** from the sidebar. Home Assistant signs you in: there is no separate account to create and no setup step. Only Home Assistant administrators can open it.

## Your first library

Boardtape asks for a library first: the folder it publishes recordings to. Inside Home Assistant it offers `/media/boardtape`, a folder in your media folder that the app prepares at every start. Keep it: it is the only folder in the media folder that Boardtape can write. A library in any other folder of `/media` cannot be created, because Boardtape cannot write its marker file there.

## Listen in Music Assistant

1. In Music Assistant's settings, add a **Filesystem (local disk)** music provider with the path `/media/boardtape`. Leave its content type at **Music**: a set with a tracklist then appears as an album, with one track per tracklist entry, so you can see what is playing and skip. If you would rather have each set as one item with a chapter list, choose **Audiobooks** instead.
2. In Music Assistant's own interface, signed in as an administrator, create a token under **Profile**, **Security**, **Long-lived access tokens**. A Home Assistant token is not a Music Assistant token.
3. In Boardtape, open **Settings**, **Players**, and choose **Music Assistant**. Boardtape finds Music Assistant in your Home Assistant and fills in its address. Paste the token and create the player, then choose the library source you added in step 1.

From then on, Boardtape tells Music Assistant to rescan that source whenever it publishes something.

## Add a recording

On Boardtape's **Ingest** screen, paste the address of a recording. Boardtape downloads it, tags it and publishes it to your library.

The PO-token provider that YouTube downloads need runs inside the app, so there is nothing else to install and no address to enter.

## Attach a tracklist with the bookmarklet

Boardtape's bookmarklet sends a tracklist from a 1001tracklists page to Boardtape, which then gives the set its chapters.

1. In Boardtape, open **Settings**, **Bookmarklet**. Check that the address shown is the one you use to open Home Assistant, and make the bookmarklet.
2. Drag **Send to Boardtape** to your browser's bookmarks bar.
3. On a tracklist's page, click it. Boardtape opens on its Ingest screen with the tracklist, ready to attach.

Your browser must be signed in to Home Assistant when you click it. If it is not, Home Assistant's sign-in page drops the tracklist, and Boardtape asks you to click the bookmarklet again once you are signed in.

## Import files you already have

Boardtape can import `.m4a` files named as yt-dlp names them, `Title [id].m4a`. Put them in Home Assistant's `share` folder, or a folder in it, for example with the Samba share app. On the **Ingest** screen, choose the folder to import from. The app reads the `share` folder only: it can never change or delete anything there.

## Options

On the app's **Configuration** tab:

- **Boardtape's own port** (`own_port`), off by default. A second way into Boardtape, outside Home Assistant's sign-in, for the bookmarklet in a browser that is not signed in to Home Assistant and for API clients. Turn it on, then choose a port under **Network** on the same tab. Open Boardtape at that port followed by `/boardtape/`, for example `http://192.168.1.20:8099/boardtape/`, and sign in with the username and password you set in Boardtape's **Settings**, **Security**. Home Assistant's sign-in does not count there.
- **Host names for the own port** (`allowed_hosts`), empty by default. On the own port, Boardtape answers IP addresses and refuses any other name it does not know, which protects it from DNS rebinding. To open it by a name, such as `homeassistant.local`, list the name here.

## Backups

Boardtape's database, settings and secrets are in the app's own data, which Home Assistant's backups include. Boardtape stops while a backup is taken and starts again afterwards, so the backup never catches its database half-written; a download that was running starts again. Restoring the backup restores Boardtape's sets, settings and library as they were.

The backup leaves out the audio Boardtape downloaded, which it keeps to make a set's files again. So after a restore, the first change to a set, such as a new performer, fails until you choose **Download again** on its page in Boardtape. Boardtape is to download it again by itself in a later version ([Boardtape/boardtape#399](https://github.com/Boardtape/boardtape/issues/399)).

Your recordings are in the media folder, not in the app's data. Include **Media** in a backup to keep them too.

## Updates

Home Assistant offers each new version of the app. Updating keeps your data and settings, and Boardtape updates its database itself when it starts.

**The update from the `0.1.0a3` app keeps none of its data.** Boardtape `0.1.0b1` cannot open a database that an alpha wrote: after the update it stops when it starts, says that its database is from an alpha, and changes nothing. To go on:

1. Before you update, take a Home Assistant backup that includes the Boardtape app. Only the `0.1.0a3` app can restore it.
2. Uninstall the app, which deletes its data, then install it again and set it up as new.
3. To use the same library folder, remove its marker file, `.boardtape-library`, at the top of the folder (`/media/boardtape`, unless you chose a folder inside it), once, before you create the library. It is a hidden file; the Samba share app's `media` share reaches it. Your recordings stay where they are.

Boardtape refuses the old folder until its marker is removed, because the marker names the installation the folder belonged to.

## How the app is protected

- Boardtape inside Home Assistant is served on Home Assistant's own address, like every app in the sidebar, and trusts Home Assistant's sign-in.
- The app's container starts as root only to prepare its data folder and `/media/boardtape`. Boardtape and the PO-token provider then run as their own users, with no root, no capabilities and no way to gain more. Boardtape can write its data folder and `/media/boardtape`, and nothing else in your media folder.
- The PO-token provider listens inside the app only; no other app can reach it.
- The app asks for no access to Home Assistant itself.

Boardtape's [security policy](https://github.com/Boardtape/boardtape/blob/main/SECURITY.md) says more, and how to report a vulnerability.

## Licences

Boardtape is free software under the GNU Affero General Public License, version 3 or later. The app also carries the PO-token provider, [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider), under the GNU General Public License, version 3, with the npm packages and libraries it uses. Their licences, and where to get their source, are in the image under `/opt/boardtape/licenses`, and in the [app's repository](https://github.com/Boardtape/home-assistant-app/tree/main/boardtape/licenses).

## Help

Report problems, with the app or with Boardtape, in [Boardtape's issues](https://github.com/Boardtape/boardtape/issues). Say that you use the Home Assistant app, and which version. The app's **Log** tab shows what Boardtape logged; leave out anything private before you paste it.
