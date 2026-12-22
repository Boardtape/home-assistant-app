#!/bin/sh
# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Makes a local app folder of the Boardtape app for the development VM, to
# check the app against a Boardtape commit that has no published image yet.
# Nothing is published: the VM's Supervisor builds the folder itself.
#
#   sh scripts/make-dev-app.sh [options] CORE OUT
#
#   CORE  a checkout of Boardtape/boardtape
#   OUT   the folder to make; it must not exist
#
# Options:
#   --ref REF        build Boardtape from REF of CORE (default origin/main)
#                    into the image, as one build with the app's own stage
#   --published      use the Dockerfile's published BOARDTAPE_IMAGE instead,
#                    as the app does (to check an update from it to REF)
#   --version V      the local app's version (default: 0.1.0b1.dev0-<commit>
#                    for --ref, the published version with --published)
#
# Both add the browser tests' stand-in source (`fake`: synthetic recordings at
# https://fake.invalid/..., no network) from CORE at REF, which the app itself
# never has. The app is `local_boardtape_dev`, "Boardtape dev", so it never
# replaces an install from this repository.
#
# Home Assistant OS's builder has no git, so the FFmpeg source that Boardtape's
# Dockerfile ADDs from git is fetched as GitHub's archive of the same commit,
# checked by its SHA-256. The script stops if that line of the Dockerfile has
# changed: update FFMPEG_COMMIT and FFMPEG_TGZ_SHA256 then.
set -eu

FFMPEG_COMMIT=74e4393595cf2b5857f0da925c4e0dd74ea306e5
FFMPEG_TGZ_SHA256=4ae3618b0d38a14bb8f86a6b90de63c4b6b55d4de8e812a4900d07d2188b54de
SITE=/opt/boardtape/venv/lib/python3.12/site-packages

REF=origin/main
PUBLISHED=0
VERSION=
while [ $# -gt 2 ]; do
  case "$1" in
    --ref) REF=$2; shift 2 ;;
    --published) PUBLISHED=1; shift ;;
    --version) VERSION=$2; shift 2 ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
done
[ $# -eq 2 ] || { sed -n '9,26p' "$0" >&2; exit 2; }
CORE=$1
OUT=$2
APP=$(cd "$(dirname "$0")/../boardtape" && pwd)

if [ -e "$OUT" ]; then
  echo "$OUT already exists; remove it first or name another folder." >&2
  exit 1
fi
REV=$(git -C "$CORE" rev-parse --short "$REF")

mkdir -p "$OUT"

if [ "$PUBLISHED" = 1 ]; then
  # The app's folder and Dockerfile as they are, plus the stand-in source.
  cp -R "$APP"/. "$OUT"/
  mkdir -p "$OUT/dev"
  git -C "$CORE" show "$REF:e2e/harness/plugins/boardtape_e2e_source.py" \
    > "$OUT/dev/boardtape_e2e_source.py"
  STANDIN=dev/boardtape_e2e_source.py
  BASE=$(sed -n 's/^ARG BOARDTAPE_IMAGE=ghcr.io\/boardtape\/boardtape:\([^@]*\)@.*/\1/p' "$APP/Dockerfile")
  : "${VERSION:=$BASE}"
else
  # One build in one context: Boardtape at REF in the folder's root, as its
  # Dockerfile expects, and the app's own files in app/. Boardtape's last stage
  # is `runtime`; the app's stage is built FROM it. What the Supervisor shows
  # (config.yaml, DOCS.md, README.md, CHANGELOG.md, the icons, translations)
  # is the app's.
  git -C "$CORE" archive "$REF" | tar -x -C "$OUT"
  CORE_DOCKERFILE="$OUT/deploy/docker/Dockerfile"
  if ! grep -q "^ADD --checksum=$FFMPEG_COMMIT https://github.com/FFmpeg/FFmpeg.git#" "$CORE_DOCKERFILE"; then
    echo "Boardtape's Dockerfile's FFmpeg line has changed; update FFMPEG_COMMIT and FFMPEG_TGZ_SHA256." >&2
    exit 1
  fi
  if ! grep -q '^FROM .* AS runtime$' "$CORE_DOCKERFILE"; then
    echo "Boardtape's Dockerfile has no stage named runtime." >&2
    exit 1
  fi
  # The sidecar must be the one Boardtape pins at REF.
  python3 "$APP/../scripts/check_pins.py" --versions-env "$OUT/deploy/versions.env"
  mkdir -p "$OUT/app"
  cp -R "$APP/rootfs" "$APP/licenses" "$OUT/app/"
  for f in config.yaml DOCS.md README.md CHANGELOG.md icon.png logo.png; do
    [ ! -e "$APP/$f" ] || cp "$APP/$f" "$OUT/$f"
  done
  rm -rf "$OUT/translations" && cp -R "$APP/translations" "$OUT/translations"
  {
    # The app's global ARG comes before the first FROM, after any parser
    # directive (# syntax=...), which must stay the first line.
    awk -v c="$FFMPEG_COMMIT" -v s="$FFMPEG_TGZ_SHA256" -v r="$(git -C "$CORE" rev-parse "$REF")" \
        -v a="$(grep '^ARG BGUTIL_IMAGE=' "$APP/Dockerfile")" '
      NR == 1 && /^# (syntax|escape|check)=/ { print; print a; next }
      NR == 1 { print a }
      /^ADD --checksum=.* https:\/\/github.com\/FFmpeg\/FFmpeg.git#/ {
        print "ADD --checksum=sha256:" s " https://github.com/FFmpeg/FFmpeg/archive/" c ".tar.gz /tmp/ffmpeg.tar.gz"
        print "RUN mkdir -p /src/ffmpeg && tar -xzf /tmp/ffmpeg.tar.gz --strip-components=1 -C /src/ffmpeg && rm /tmp/ffmpeg.tar.gz"
        next
      }
      /^ARG BOARDTAPE_REVISION=unknown$/ { print "ARG BOARDTAPE_REVISION=" r; next }
      { print }
    ' "$CORE_DOCKERFILE"
    echo
    # shellcheck disable=SC2016 # ${BOARDTAPE_IMAGE} is the Dockerfile's, not the shell's.
    grep -v '^ARG BOARDTAPE_IMAGE=\|^ARG BGUTIL_IMAGE=' "$APP/Dockerfile" \
      | sed -e 's#^FROM ${BOARDTAPE_IMAGE}$#FROM runtime#' \
            -e 's# rootfs/# app/rootfs/#' -e 's# licenses/ # app/licenses/ #'
  } > "$OUT/Dockerfile"
  STANDIN=e2e/harness/plugins/boardtape_e2e_source.py
  : "${VERSION:=0.1.0b1.dev0-$REV}"
fi

cat >> "$OUT/Dockerfile" <<EOF

# ---- development VM only: not part of the app ----
COPY $STANDIN $SITE/
RUN d=$SITE/boardtape_e2e_source-0.dist-info \\
 && mkdir -p "\$d" \\
 && printf 'Metadata-Version: 2.1\nName: boardtape-e2e-source\nVersion: 0\n' > "\$d/METADATA" \\
 && printf '[boardtape.sources]\nfake = boardtape_e2e_source:StandInSource\n' > "\$d/entry_points.txt"
EOF

python3 - "$OUT/config.yaml" "$VERSION" "$REV" "$PUBLISHED" <<'PY'
import re, sys
path, version, rev, published = sys.argv[1:]
text = open(path, encoding="utf-8").read()
built = "the published image" if published == "1" else f"Boardtape at {rev}"
for key, value in {
    "name": "Boardtape dev",
    "version": f'"{version}"',
    "slug": "boardtape_dev",
    "panel_title": "Boardtape dev",
}.items():
    text, n = re.subn(rf"^{key}:.*$", f"{key}: {value}", text, count=1, flags=re.MULTILINE)
    assert n == 1, key
text = re.sub(
    r"^description: >-\n(  .*\n)+",
    f"description: Development build of the Boardtape app from {built}, with the stand-in source, "
    "for the development VM only.\n",
    text, count=1, flags=re.MULTILINE,
)
open(path, "w", encoding="utf-8").write(text)
PY

echo "Made $OUT: Boardtape dev $VERSION, $( [ "$PUBLISHED" = 1 ] && echo "from the published image" || echo "from $REF at $REV")."
