# Licences of the PO-token sidecar inside the Boardtape app

The Boardtape app carries the PO-token sidecar, [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider), inside its image ([ADR-0030](https://github.com/Boardtape/boardtape/blob/main/docs/adr/0030-home-assistant-app-runtime.md) decisions 8 and 11). It is copied unchanged from the sidecar's own image, at the tag and digest in the app's `Dockerfile`, to `/opt/bgutil-ytdlp-pot-provider/app`. This folder is in the image at `/opt/boardtape/licenses/home-assistant-app/`. Boardtape's own licences, and those of everything else in Boardtape's image, are beside it in `/opt/boardtape/licenses/`.

## The sidecar's server: GPL-3.0-only

The sidecar's server is licensed under the GNU General Public License, version 3 only. Its licence is at `/opt/boardtape/licenses/bgutil-ytdlp-pot-provider/LICENSE`, the same file as the PO-token plugin's, from the same repository and release.

**Its source.** The server is in the image as its own source code, in `/opt/bgutil-ytdlp-pot-provider/app/src`, with its `package.json` and `deno.lock`. The complete source of the release the app carries is the tag of the same version in [Brainicism/bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider/tags): the version in the `BGUTIL_IMAGE` tag of the app's `Dockerfile`, without its `-deno` suffix. If that tag is ever not available, ask in [Boardtape/boardtape's issues](https://github.com/Boardtape/boardtape/issues) and the Boardtape maintainers will give you a copy of it.

## Its npm packages

The sidecar's `node_modules` holds the npm packages it runs, each with the licence file it was published with, in place. `npm/packages.json` lists the packages that were published without one, and where their licence is: in another file of the package, or in a folder under `npm/`.

## The libraries that canvas bundles

The `canvas` npm package bundles native libraries in `node_modules/canvas/build/Release`: cairo, GLib, Pango, FreeType, HarfBuzz and others, under the LGPL, MIT-style, BSD-style and other licences. `canvas-libraries/libraries.json` names, for each library file, the folder that holds its notices. Those are the copyright files of the same libraries in Debian 12, and the licence texts they refer to are in `canvas-libraries/common-licenses/`. canvas's prebuilt binaries do not record which versions of the libraries they bundle, so these are each library's notices, not those of the exact build.

## The check

`scripts/check_licences.py`, in the app's repository, runs in the built image in CI on amd64 and arm64. It fails when a package in `node_modules` or a library in canvas's `build/Release` has no licence file in place or here.
