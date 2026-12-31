# Boardtape for Home Assistant

Boardtape is an open-source archiver for live performances: DJ sets, concerts and festival streams. It downloads a recording, attaches its tracklist, and publishes a chaptered file to Home Assistant's media folder, where Music Assistant and Home Assistant's media browser can play it.

This page is for Home Assistant users. Boardtape's own documentation is in [its repository](https://github.com/Boardtape/boardtape).

## What you need

- Home Assistant 2026.12.0 or later, on Home Assistant OS.
- A 64-bit machine: amd64 (x86-64) or arm64 (aarch64), such as a Raspberry Pi 4 or 5.
- About 250 to 300 MiB of memory while Boardtape is idle, and room in your media folder for the recordings. The figure Home Assistant shows for the app can read higher after downloads and imports, because it includes file cache: files the system keeps in memory, and gives up when memory is short. In testing it read up to about 420 MiB.
- More memory while Boardtape processes a recording, the longer the recording is: about 45 MiB more for a one-hour set, 130 MiB for five hours and 240 MiB for ten. If a job in **Activity** says the system stopped `ffmpeg` or `ffprobe` because memory ran out, free some memory, then retry the job. [Boardtape's documentation](https://docs.boardtape.org/users/how-to/find-out-why-a-job-failed/#if-a-job-runs-out-of-memory) has the details.
- [Music Assistant](https://www.music-assistant.io/), version 2.10 or later, if you want to listen to your sets there.

## Install

1. In Home Assistant, open **Settings**, **Apps**, and choose **Install app**. The app store opens.
2. Open the menu at the top right, **Repositories**, and add `https://github.com/Boardtape/home-assistant-app`. Or let [this link](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FBoardtape%2Fhome-assistant-app) open your Home Assistant with the address filled in.
3. Find **Boardtape** in the store and **Install** it, once. Home Assistant builds it on your machine from Boardtape's published image; that takes a few minutes (about three on a small amd64 computer; allow more on a slower one). Wait for **Start** to appear.

   **Do not press Install a second time.** If you open this **Documentation** tab while the app installs and go back, Home Assistant can show **Install** again, as if nothing were running. The first install is still running. A second one ends with a message that the install failed, because by then the app is installed. If that happens, look at the app's page: when it offers **Start**, the app is installed.
4. **Start** it, and turn on **Show in sidebar**.

Open **Boardtape** from the sidebar. Home Assistant signs you in: there is no separate account to create and no setup step. Only Home Assistant administrators can open it.

**Save your changes before you leave Boardtape through Home Assistant's sidebar.** Home Assistant takes Boardtape's page away without asking, so changes you have not saved are lost, in the chapter editor, a set's details and the settings forms alike. Boardtape cannot stop that, and says so at the foot of the window while there is something to save.

## Your first library

A library is the folder Boardtape publishes recordings to. Boardtape opens on an empty **Archive**, which shows the steps that fill it: choose the first, **Create a library** (**Settings**, **Libraries** and the **Ingest** screen lead to the same form). Inside Home Assistant the form offers `/media/boardtape`, a folder in your media folder that the app prepares at every start. Keep it: it is the only folder in the media folder that Boardtape can write. A library in any other folder of `/media` cannot be created, because Boardtape cannot write its marker file there.

## Listen in Music Assistant

1. In Music Assistant's settings, open **Music**, choose **Add a music source**, search for **Local files** and choose **Add**, or **+** if you already have such a source. Choose **Music** as what to add. Open **Home Assistant media folder**, then `boardtape`, and choose **Finish** once `/media/boardtape` is shown below the list. With **Music**, a set with a tracklist appears as an album, with one track per tracklist entry, so you can see what is playing and skip. If you would rather have each set as one item with a chapter list, choose **Audiobooks** instead.

   These are the steps in Music Assistant 2.11. In Music Assistant 2.10, add a **Filesystem (local disk)** music provider instead, type the path `/media/boardtape`, and leave the content type at **Music**.
2. In Music Assistant's own interface, signed in as an administrator, create a token under **Settings**, **Profile**, **Security**, **Long-lived access tokens**. A Home Assistant token is not a Music Assistant token.
3. In Boardtape, open **Settings**, **Players**, and choose **Music Assistant**. Boardtape finds Music Assistant in your Home Assistant and fills in its address. If it is not found, start Music Assistant and open the page again, or enter its address yourself, as you open its interface. Paste the token and create the player, then choose the library source you added in step 1. The form begins with these three steps, and a player that has no library source yet shows **Choose a library source** in the list of players.

From then on, Boardtape tells Music Assistant to rescan that source whenever it publishes something.

To tell Jellyfin, Plex, Navidrome or a receiver of your own instead, use [the webhook player](https://docs.boardtape.org/users/how-to/notify-a-media-server/).

**Correct titles and other details in Boardtape, not in Music Assistant.** Music Assistant keeps its own edits to a track or an album only until the file changes, and Boardtape changes the file whenever it publishes a set again, for a new tracklist or new artwork, for example. Edit the performance's details in Boardtape, and a track's title in the chapter editor on its page, and the change reaches Music Assistant with the next rescan.

## Add a recording

On Boardtape's **Ingest** screen, paste the address of a recording and choose **Preview**, then **Add**. Boardtape downloads it, tags it and publishes it to your library. **Activity** follows each step, and **Archive** lists the set once it is in.

Boardtape keeps the audio it downloaded, in the app's own data, so that a new tracklist or new details make the set's files again without a new download. It keeps it until the set is removed for good, 30 days after you delete it, so allow room for it on Home Assistant's disk as well as in the media folder.

The PO-token provider that YouTube downloads need runs inside the app, so there is nothing else to install and no address to enter.

## Subscribe to a playlist or a channel

Paste the address of a YouTube playlist or channel on the **Ingest** screen and choose **Preview**, then **Subscribe**. Choose how often Boardtape checks it, how far back to go, and, if you like, which titles to add. Boardtape then adds each new recording it finds. **Settings**, **Subscriptions** lists them: each can be run now, paused, resumed or deleted, and deleting one keeps the recordings it added.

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

- **Boardtape's own port** (`own_port`), off by default. A second way into Boardtape, outside Home Assistant's sign-in, for the bookmarklet in a browser that is not signed in to Home Assistant and for API clients. Turn it on and save. Then, under **Network** on the same tab, turn on **Show disabled ports**: Home Assistant hides a port that has no number yet, so without the switch there is no field to fill in. Enter a port of your choice for Boardtape's own port, such as 8099, and save. Open Boardtape at that port followed by `/boardtape/`, for example `http://192.168.1.20:8099/boardtape/`, and sign in with the username and password you set in Boardtape's **Settings**, **Security**. Home Assistant's sign-in does not count there.

  **If you lose this password,** open Boardtape from Home Assistant's sidebar, then **Settings**, **Security**, and choose **Reset a lost password**. It asks for a new password and not the current one, because you came through Home Assistant. It signs out every browser signed in as you on the own port; your API keys keep working. On the own port itself, changing the password still needs the current one.

- **Host names for the own port** (`allowed_hosts`), empty by default. On the own port, Boardtape answers IP addresses and refuses any other name it does not know, which protects it from DNS rebinding. To open it by a name, such as `homeassistant.local`, list the name here. Write the name alone, with no port and no `http://`: for `http://homeassistant.local:8099/boardtape/` the entry is `homeassistant.local`. Home Assistant refuses an entry with a port, `http://` or a wildcard in it when you save. An IP address needs no entry.

## Backups

**Include both the Boardtape app and Media in your backups.** Boardtape needs both to go on publishing after a restore.

Boardtape's database, settings and secrets are in the app's own data, which Home Assistant's backups include. Boardtape stops while a backup is taken and starts again afterwards, so the backup never catches its database half-written; a download that was running starts again. Restoring the backup restores Boardtape's sets and settings as they were. The recordings themselves are in the media folder, and come back only with **Media** (below).

**Each backup of the app also holds the app's image.** Home Assistant builds the Boardtape app on your device, and puts what it built in every backup that includes the app. That adds about 180 MB to each backup when backups are compressed, as they are by default, and more when they are not. The figure is the size of the `0.1.0rc2` app's image on arm64; it was not measured in a backup. Boardtape is stopped while the image is copied too, so a backup keeps it stopped for longer than its own data would.

The backup leaves out the audio Boardtape downloaded, which it keeps to make a set's files again. After a restore, if your library's folder is in place, Boardtape gets it back when it needs it: the first change to a restored set, such as a new performer or a new tracklist, downloads the recording again from its source first, then publishes the change. **Activity** shows the download as an ordinary step. Only a set you change is downloaded, one at a time, so a restore starts no downloads by itself. A set that was imported from the `share` folder, or whose source was deleted from Boardtape, cannot be downloaded again: it shows **Needs attention**, and you can import its file again. **Republish** on a set's page, after a library check found a file missing, asks first and offers **Download again**.

**If you restore the app without Media, on a new or wiped machine,** your sets are listed, but nothing can be published to their library. Its folder also held a hidden file, `.boardtape-library`, by which Boardtape knows the library. Without it Boardtape writes nothing there, as when a disk is missing, and a job that tries ends with `storage.not_a_library`. To go on:

- **If any backup has your media folder,** restore **Media** from it. The library then works again.
- **If none has,** the restored sets cannot be published again in this version. In **Settings**, **Libraries**, create a new library with another name, in the same folder, `/media/boardtape`, and add your recordings to it again. Do this only when you have no backup of the media folder: the folder then belongs to the new library, and the old one stays unusable.

**After Media is restored, the library's folders can be read only by their owner,** the user Boardtape runs as. Home Assistant gave them back that way when it was tried, on Supervisor 2026.12.4, although the backup held them readable by every app. Boardtape and Music Assistant go on working as before. Another app that reads the library might not be able to.

## Updates

Home Assistant offers each new version of the app. Take a backup that includes the app before you update: Home Assistant offers one when it updates. Updating keeps your data and settings, and Boardtape updates its database itself when it starts. An update from the `0.1.0b1` app or a later one keeps all its data.

**After the update from the `0.1.0rc2` app or an earlier one, subscriptions start again from what is listed now.** A subscription now remembers every recording it has seen, where it used to mark one. Its first check after the update adds what is listed above the recording the older version had marked, as that version would have, and takes everything else it reads for seen. A recording that the older version missed is not added by itself: paste its address on the **Ingest** screen. Look at subscriptions to a playlist that is not newest first, and to a channel by its address without a tab.

**The update from the `0.1.0a3` app keeps none of its data.** This version of Boardtape cannot open a database that an alpha wrote: after the update it stops when it starts, says that its database is from an alpha, and changes nothing. To go on:

1. Before you update, take a Home Assistant backup that includes the Boardtape app. Only the `0.1.0a3` app can restore it.
2. Uninstall the app, which deletes its data, then install it again and set it up as new.
3. To use the same library folder, remove its marker file, `.boardtape-library`, at the top of the folder (`/media/boardtape`, unless you chose a folder inside it), once, before you create the library. It is a hidden file; the Samba share app's `media` share reaches it. Your recordings stay where they are.

Boardtape refuses the old folder until its marker is removed, because the marker names the installation the folder belonged to.

## How the app is protected

- Boardtape inside Home Assistant is served on Home Assistant's own address, like every app in the sidebar, and trusts Home Assistant's sign-in. Only Home Assistant administrators can open it.
- Because it shares that address, Home Assistant and every other app you have installed can act in Boardtape as the administrator who is signed in, and a flaw in Boardtape's pages could expose your Home Assistant session. Boardtape inside Home Assistant is as trusted as your other apps: install only apps you trust.
- On a computer you share, signing out of Home Assistant ends access to Boardtape within 15 minutes.
- The app's container starts as root only to prepare its data folder and `/media/boardtape`. Boardtape and the PO-token provider then run as their own users, with no root, no capabilities and no way to gain more. Boardtape can write its data folder and `/media/boardtape`, and nothing else in your media folder.
- The PO-token provider listens inside the app only; no other app can reach it.
- The app asks for no access to Home Assistant itself.

Boardtape's [security policy](https://github.com/Boardtape/boardtape/blob/main/SECURITY.md) says more, and how to report a vulnerability.

## Licences

Boardtape is free software under the GNU Affero General Public License, version 3 or later. The app also carries the PO-token provider, [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider), under the GNU General Public License, version 3, with the npm packages and libraries it uses. Their licences, and where to get their source, are in the image under `/opt/boardtape/licenses`, and in the [app's repository](https://github.com/Boardtape/home-assistant-app/tree/main/boardtape/licenses).

## Help

Boardtape's [troubleshooting page](https://github.com/Boardtape/boardtape/blob/main/docs/troubleshooting.md) says what each error code on a job in **Activity** means, and what to do about it. A failed job shows why it failed in the list, and whether a retry can help. **Settings**, **Diagnostics** reports how Boardtape is doing, beginning with its verdict and what to do about it; **Copy the report** copies it as text for a bug report, with passwords and keys removed.

Report problems, with the app or with Boardtape, in [Boardtape's issues](https://github.com/Boardtape/boardtape/issues). Say that you use the Home Assistant app, and which version. The app's **Log** tab shows what Boardtape logged; leave out anything private before you paste it.
