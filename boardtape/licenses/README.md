# Licences of the PO-token sidecar inside the Boardtape app

The Boardtape app carries the PO-token sidecar, [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider), inside its image ([ADR-0030](https://github.com/Boardtape/boardtape/blob/main/docs/adr/0030-home-assistant-app-runtime.md) decisions 8 and 11). This folder is in the image at `/opt/boardtape/licenses/home-assistant-app/`. Boardtape's own licences, and those of everything else in Boardtape's image, are beside it in `/opt/boardtape/licenses/`.

## How the app reaches your device

Boardtape publishes no image of the app. When you install or update the app, Home Assistant's Supervisor builds it on your device from the app's `Dockerfile`. The Supervisor downloads two images, each pinned by digest in that `Dockerfile`: Boardtape's own published image, from `ghcr.io`, and the sidecar's image, `brainicism/bgutil-ytdlp-pot-provider`, from its upstream registry, Docker Hub. The build copies the sidecar's `/app` folder, unchanged, to `/opt/bgutil-ytdlp-pot-provider/app` in the app's image.

## The sidecar's server: GPL-3.0-only

The sidecar's server is licensed under the GNU General Public License, version 3 only. Its licence is at `/opt/boardtape/licenses/bgutil-ytdlp-pot-provider/LICENSE`, the same file as the PO-token plugin's, from the same repository and release.

**Its source.** The server is in the image as its own source code, in `/opt/bgutil-ytdlp-pot-provider/app/src`, with its `package.json` and `deno.lock`. The complete source of the release the app carries is the tag of the same version in [Brainicism/bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider/tags): the version in the `BGUTIL_IMAGE` tag of the app's `Dockerfile`, without its `-deno` suffix. If that tag is ever not available, ask in [Boardtape/boardtape's issues](https://github.com/Boardtape/boardtape/issues) and the Boardtape maintainers will give you a copy of it.

## Its npm packages

The sidecar's `node_modules` holds the npm packages it runs, each with the licence file it was published with, in place. `npm/packages.json` lists the packages that were published without one, and where their licence is: in another file of the package, or in a folder under `npm/`.

One package compiles other projects' code into its files. `quickjs-wasi` 2.2.0 (MIT) is a JavaScript engine compiled to WebAssembly with wasi-sdk 32. `npm/packages.json` records each of its WebAssembly files by SHA-256, and the code built into them, with the release, licence and notices of each:

| Code | Release | Licence | In | Notices in `npm/quickjs-wasi/` |
|---|---|---|---|---|
| QuickJS-NG | commit `dec01236`, quickjs-wasi's submodule | MIT | `quickjs.wasm` | `LICENSE.quickjs-ng` |
| wasi-libc, with parts from musl, cloudlibc and dlmalloc | wasi-sdk 32's, commit `2fc32bc8` | Apache-2.0 WITH LLVM-exception OR Apache-2.0 OR MIT; musl MIT, cloudlibc BSD-2-Clause, dlmalloc CC0-1.0 | `quickjs.wasm` | `wasi-libc-wasi-sdk-32/` |
| LLVM compiler-rt | wasi-sdk 32's llvm-project, commit `4434dabb` | Apache-2.0 WITH LLVM-exception, and NCSA OR MIT for older code | `quickjs.wasm` | `llvm-wasi-sdk-32/compiler-rt-LICENSE.TXT` |
| Mbed TLS | 4.0.0 | Apache-2.0 OR GPL-2.0-or-later | `extensions/crypto/crypto.so` | `mbedtls-4.0.0/` |
| TF-PSA-Crypto, with Project Everest's Curve25519 | 1.0.0 | Apache-2.0 OR GPL-2.0-or-later; Everest's files Apache-2.0 | `extensions/crypto/crypto.so` | `tf-psa-crypto-1.0.0/` |
| ada | 3.4.3 | MIT OR Apache-2.0 | `extensions/url/url.so` | `ada-3.4.3/` |
| LLVM libc++, its `string.cpp` | wasi-sdk 32's llvm-project, commit `4434dabb` | Apache-2.0 WITH LLVM-exception, and NCSA OR MIT for older code | `extensions/url/url.so` | `llvm-wasi-sdk-32/libcxx-LICENSE.TXT` |

The other four extensions (`base64`, `encoding`, `headers`, `structured-clone`) are quickjs-wasi's own C.

These were read on 2026-12-22 from the files and from quickjs-wasi's source at its `quickjs-wasi@2.2.0` tag. Its `Makefile` names the code each file is built from, and the files' own strings name the rest. Each binary names the compiler that built it, `clang version 22.1.0-wasi-sdk`, with the llvm-project commit of wasi-sdk 32. `quickjs.wasm` carries wasi-libc's and dlmalloc's source paths from that release, and `url.so` carries libc++'s. The versions of Mbed TLS, TF-PSA-Crypto and ada are those that the vendored sources' headers declare. The notices were copied unchanged from those sources at those commits and tags. Not resolved: the files were not rebuilt from that source. They are tied to it by what they contain, not by a rebuild.

## The libraries that canvas bundles

The sidecar's `canvas` npm package, version 3.2.3, bundles native libraries in `node_modules/canvas/build/Release`: 26 files on amd64 and 27 on arm64. They are the files of canvas 3.2.3's own release assets, byte for byte. canvas builds them with its prebuild recipe: the `prebuild/Linux/` scripts on the `v3-prebuilds` branch of [Automattic/node-canvas](https://github.com/Automattic/node-canvas), at the commit that built 3.2.3, run in one builder image per architecture.

`canvas-libraries/libraries.json` is the inventory. For each bundled file, on each architecture, it gives:

- its library and that library's exact release, with the evidence for the release;
- the file's SHA-256;
- for its library: the licence grants, the source archives with their URLs and SHA-256 checksums and how each was checked, the step of the prebuild recipe that made it, any code embedded in it under other terms, and anything not resolved;
- the folder in `canvas-libraries/` that holds that release's notices.

It also records canvas's release assets, the recipe's commit and files with their checksums, and the two builder images by digest.

| Library | Release | Licence | Notices | Files |
|---|---|---|---|---|
| cairo | 1.16.0 | LGPL-2.1-only OR MPL-1.1 | `cairo-1.16.0` | both |
| GLib | 2.67.1 | LGPL-2.1-or-later | `glib-2.67.1` | both |
| Pango | 1.48.0 | LGPL-2.0-or-later | `pango-1.48.0` | both |
| GdkPixbuf | 2.42.2 | LGPL-2.1-or-later | `gdk-pixbuf-2.42.2` | both |
| GNU FriBidi | 1.0.10 | LGPL-2.1-or-later | `fribidi-1.0.10` | both |
| librsvg | 2.52.8 | LGPL-2.1-or-later, with Rust crates | `librsvg-2.52.8` | both |
| GCC's libstdc++ | Debian 10's 8.3.0-6 | GPL-3.0-or-later WITH GCC-exception-3.1 | `gcc-8-8.3.0-6` | both |
| FreeType | 2.10.4 | FTL OR GPL-2.0-or-later | `freetype-2.10.4` | both |
| Fontconfig | 2.13.1 | HPND-sell-variant | `fontconfig-2.13.1` | both |
| HarfBuzz | 2.7.4 | "Old MIT" | `harfbuzz-2.7.4` | both |
| pixman | 0.40.0 | MIT | `pixman-0.40.0` | both |
| libpng | 1.6.37 | libpng-2.0 | `libpng-1.6.37` | both |
| libjpeg-turbo | 2.0.6 | IJG AND BSD-3-Clause AND Zlib | `libjpeg-turbo-2.0.6` | both |
| GIFLIB | 5.2.1 | MIT | `giflib-5.2.1` | both |
| PCRE | 8.44 | BSD-3-Clause | `pcre-8.44` | both |
| libffi | 3.3 | MIT | `libffi-3.3` | both |
| node-canvas | 3.2.3 | MIT | in place: `node_modules/canvas/Readme.md`, `node_modules/node-addon-api/LICENSE.md` | both |
| libxml2 | 2.9.10 | MIT | `libxml2-2.9.10` | amd64 |
| Expat | 2.2.10 | MIT | `expat-2.2.10` | amd64 |
| zlib | 1.2.11 | Zlib | `zlib-1.2.11` | amd64 |
| libxml2 | Debian 10's 2.9.4+dfsg1-7+deb10u6 | MIT | `libxml2-2.9.4+dfsg1-7+deb10u6` | arm64 |
| ICU | Debian 10's 63.1-6+deb10u3 | Unicode-DFS-2016 AND ICU, and others | `icu-63.1-6+deb10u3` | arm64 |

The inventory gives each library's grants in full, including those of the code embedded in it. Each notice folder holds that release's own licence and copyright files, copied unchanged from its source archive. Where code embedded in a library carries other terms, an `embedded-notices.txt` file in its folder copies those notices verbatim from the source files compiled in. librsvg's folder also holds the licence files of the 263 Rust crates vendored in its archive, with `vendor/crates.tsv` listing each crate's version and declared licence, librsvg's lock file, and the notices of the Rust standard library from each builder's toolchain. The lock file is `Cargo.lock.txt`: librsvg 2.52.8's `Cargo.lock`, unchanged but for its name, the record of which crate versions the archive vendors. Under its own name GitHub's dependency graph would read it as a Rust project of the app's repository, and Dependabot would raise its crates' advisories as the app's. Nothing builds from it, and it lists crates that librsvg uses only to build, test or benchmark, or only on other platforms. For the three files Debian built, the folder holds Debian's copyright file and the list of Debian's patches. `common-licenses/` holds the complete licence texts that notices refer to where a release does not ship the text itself.

**amd64 and arm64 differ.** On arm64, the builder's loader finds Debian 10's libxml2, which links Debian's ICU, rather than the recipe's own build of libxml2. It finds Expat and zlib under `/lib`, which the recipe does not bundle. So arm64 carries Debian's libxml2 and ICU, and no Expat or zlib.

**On arm64, canvas cannot be loaded.** `libfontconfig.so.1` and `librsvg-2.so.2` need `libexpat.so.1`, which neither the sidecar's own image nor the app's has. The sidecar runs without canvas there, as it does in its own image. The files are still copied into the app, so their records and notices are here too.

### How the records were made and checked

On 2026-12-22, against the sidecar image the app's `Dockerfile` pins:

1. **The files are canvas 3.2.3's release assets.** Every file in `build/Release` of the sidecar image, on each architecture, was compared byte for byte with the same file in canvas 3.2.3's Linux release asset for that architecture. All 26 files on amd64 and 27 on arm64 are identical. The sidecar's `server/deno.lock` at its tag pins `canvas@3.2.3`.
2. **The recipe.** The `v3-prebuilds` commit `e8d2275abdfbe85ce4241b90732d1eeef14fb3a6`, "build 3.2.3", was made 15 minutes before the assets were published. Its workflow builds `v3.2.3` in the image `zbbjornson/canvas-prebuilt:11` on amd64 and `chearon/canvas-prebuilt-arm:1` on arm64.
3. **The builder images.** Docker Hub shows that neither tag has been pushed since before the 3.2.3 build (2024-06-19 and 2025-06-18). Both images were pulled at those digests. Their histories run the recipe's `Dockerfile` steps on Debian 10. The amd64 image differs only in where its OpenSSL step downloads from, and OpenSSL is not bundled. Every bundled file's code and data sections (`.text`, `.rodata`, `.data` and `.eh_frame`) are identical to the library that the builder image's loader resolves. Only the sections that `patchelf --set-rpath` and `strip --strip-unneeded` change differ.
4. **The source archives.** Each source archive the recipe downloads was downloaded again. Each is byte for byte the copy inside both builder images. Where the publisher gives a checksum (GNOME's `.sha256sum`, cairo's `.sha1`, pixman's `.sha512`), it agrees. The builders' unpacked source trees equal the archives, except for files that `configure` or `make` regenerates. No patch is applied.
5. **The releases.** Each library's version was read from the library itself: its own version function, called in the app's image on each architecture (`cairo_version_string()`, `pango_version_string()`, `glib_*_version`, `xmlParserVersion` and so on), or its version text where it cannot be loaded. Debian's three files were matched, section by section, with the binary packages of Debian 10. libxml2 matches `2.9.4+dfsg1-7+deb10u6` and no other buster revision, ICU matches `63.1-6+deb10u3`, and libstdc++ matches `8.3.0-6`. These are the versions that `dpkg` lists in the builders.
6. **The notices** were copied from those source archives, and from Debian's source packages at `snapshot.debian.org`. The Rust standard library's notices come from each builder image's own toolchain.

None of the downloaded archives is in this repository, and nothing in the app's build or CI downloads them.

### What is not resolved

`libraries.json` records these under `unresolved`, the inventory's and each library's:

- GitHub no longer keeps the log of the workflow run that built the 3.2.3 assets. The bundled files are tied to the builder images by the section comparison above, not by a rebuild.
- Each builder image's Debian 10 base is known by its layer, not by an image digest.
- Which `node-addon-api` release was compiled into `canvas.node` is not recorded. canvas has no lockfile, and the newest release its `^7.0.0` allowed at the time was 7.1.1.
- libjpeg-turbo's source is GitHub's generated archive of its `2.0.6` tag, as the recipe downloads it. GitHub does not promise to keep such archives byte for byte.
- It is not worked out which of librsvg's 263 vendored crates are linked in: the notices of all of them are here. Rust 1.79.0, the amd64 builder's toolchain, ships no list of its standard library's own dependencies, so their notices are not reproduced for amd64.
- GCC's own source archive was not downloaded: its checksum is the one in Debian's `.dsc`.

## Using a modified library in place of a bundled one

You can build the app on your own Home Assistant with a library of your own, such as a modified build of one of the libraries above, in place of the one canvas bundles. Home Assistant builds the app from its folder, and a local app is built the same way.

1. **Build your library for the device's architecture, compatible with the one it replaces.** It keeps the same file name and `soname` (for example `libfribidi.so.0`), offers at least the symbols the bundled one does, and needs no newer C library than the app's image has (Debian 12's). The simplest way is the recipe itself: start from the source archive in `libraries.json`, make your change, and build it with the step the inventory names for that library, in the builder image its `recipe.builders` entry names, by digest. Then set its `RUNPATH` as the recipe's `bundle.sh` does, `patchelf --set-rpath '$ORIGIN' <file>`, so that it finds the other bundled libraries.
2. **Make a local copy of the app.** Copy the `boardtape` folder of [Boardtape/home-assistant-app](https://github.com/Boardtape/home-assistant-app), at the version you run, into a new folder in your Home Assistant's `/local_apps` folder, for example `/local_apps/boardtape_local`. The Samba share and SSH apps reach it. In the copy's `config.yaml`, set `slug: boardtape_local` and `name: Boardtape (local)`, so that it is a separate app and does not replace the one you installed from the repository.
3. **Add your library.** In the copy, make a folder `canvas-replacements` and put your file in it, named as the file it replaces. Then add this line at the end of the copy's `Dockerfile`:

   ```dockerfile
   COPY --chown=0:0 --chmod=0644 canvas-replacements/ /opt/bgutil-ytdlp-pot-provider/app/node_modules/canvas/build/Release/
   ```

4. **Install it.** In Home Assistant, open the app store, choose **Check for updates** from its menu, and install **Boardtape (local)** from **Local apps**. The Supervisor builds it on your device with your library in place.

The local app has its own data: it does not share the settings, database or backups of the app you installed from the repository. It does make `/media/boardtape`, and its first library's form offers that folder, which the repository app's library already uses. Boardtape refuses a folder that another installation's library has marked, so give the local app's library a folder of its own. For example, in the SSH app's terminal, run `mkdir /media/boardtape-local && chown 1000:1000 /media/boardtape-local`, and enter `/media/boardtape-local` as the folder. A rebuild, such as **Rebuild** on the app's page, builds it again from the folder.

Your file is in the image at `/opt/bgutil-ytdlp-pot-provider/app/node_modules/canvas/build/Release/`. On amd64 the sidecar loads canvas when it starts, and so your library. On arm64 the sidecar cannot load canvas at all (see above), so a replacement there changes nothing that runs.

The app's CI does this on amd64 and arm64 with a FriBidi whose version text was changed (`tests/test_canvas_replacement.py`). The test checks that the file in place is the replacement and that the dynamic loader loads it from canvas's Pango. On amd64 it checks that the running sidecar has it loaded. On arm64 it checks that canvas still cannot be loaded, for the reason above, and on both that the sidecar answers. Minting a real PO token with a replacement in place needs the network, so it is a manual release check, not a CI test.

## The check

`scripts/check_licences.py`, in the app's repository, runs in the built image in CI on amd64 and on arm64. It fails when:

- a package in `node_modules` has no licence file, in place or here;
- `quickjs-wasi` is not the recorded version, one of its WebAssembly files is not byte for byte the recorded file, or a notice of the code built into them is missing;
- the records in `libraries.json` are incomplete for either architecture;
- the image's canvas is not the recorded version;
- a file in canvas's `build/Release` is not recorded, or is not byte for byte the recorded file;
- a recorded file or notice is missing;
- a file here has a name that GitHub's dependency graph reads as a project's manifest, such as `Cargo.lock`.

So a new release of the sidecar that brings another canvas or another `quickjs-wasi`, or other libraries, fails until this folder is brought up to date. For canvas, the next section says how. For `quickjs-wasi`, read the new release's `Makefile` and files as above, and update its record in `npm/packages.json` and its notices in `npm/quickjs-wasi/`.

## When the sidecar's canvas changes

`scripts/canvas_inventory.py`, in the app's repository, rebuilds this folder's records and notices. A person runs it by hand, as research. CI and the app's build never run it, and the app's tests check that no workflow names it.

It downloads the source archives, the recipe's files and the SPDX licence texts into a work folder outside the repository: by default `boardtape-canvas-inventory` in the system's temporary folder, or `--work DIR`. With Docker, it also pulls the sidecar image that the app's `Dockerfile` pins and the two builder images, by digest. Nothing it downloads is committed, and it refuses a work folder inside the repository.

From the repository's root, after the `Dockerfile` pins the new sidecar:

1. In `canvas-libraries/libraries.json`, record the new releases: canvas's version and release assets, the recipe's commit and builder images, and for each library its release, its evidence and its source archives' URLs and SHA-256 checksums, as their publishers give them. Give a new bundled file a record in `files` for each architecture, with its library and evidence. Name each library's notice files in its `notices`.
2. `python3 -I scripts/canvas_inventory.py fetch` downloads all of that. It checks each archive against its recorded checksum and unpacks it. It downloads nothing that is already in the work folder with the right checksum. `--dry-run` only lists what it would download and run, and `--offline` downloads and pulls nothing.
3. `python3 -I scripts/canvas_inventory.py notices` writes each library's notice folder from the unpacked sources, and the SPDX texts in `common-licenses`. Which source files' notices go into an `embedded-notices.txt` is set in the script (`EMBEDDED`): update it with the releases.
4. `python3 -I scripts/canvas_inventory.py records` updates the files' and the recipe's checksums in `libraries.json`, and fails on a bundled file that has no record yet.
5. `python3 -I scripts/check_licences.py --records-only` checks the records, and the image check in CI checks them against the built image.

The script does not decide which release a file is. Check that by hand, as [How the records were made and checked](#how-the-records-were-made-and-checked) says. `python3 -I scripts/canvas_inventory.py compare FILE FILE` gives the section comparison of a bundled file with the library a builder image or a Debian package holds. Record what stays unresolved.
