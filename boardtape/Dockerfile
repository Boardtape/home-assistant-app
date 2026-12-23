# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# The Boardtape app's image (ADR-0030). The Supervisor builds it on the user's
# device when the app is installed or updated. It downloads nothing but the two
# images below, each pinned by the digest of its multi-arch index, so every
# device builds the same image (ADR-0005).
#
# BOARDTAPE_IMAGE is Boardtape's published image. Its version is the app's
# `version` in config.yaml. A check built from another Boardtape commit (the
# development VM's, before that commit is published) passes another image here;
# see scripts/make-dev-app.sh. Nothing in this repository publishes an image.
#
# BGUTIL_IMAGE is the PO-token sidecar at the tag@digest that the Boardtape
# commit of BOARDTAPE_IMAGE pins in deploy/versions.env, so that its major
# version matches the plugin's (scripts/check_pins.py keeps them equal).
ARG BOARDTAPE_IMAGE=ghcr.io/boardtape/boardtape:0.1.0rc1@sha256:e004da52745558a05fd50149d6ff86681b38f9a38eb0a91472eb19e7a7e781d7
ARG BGUTIL_IMAGE=brainicism/bgutil-ytdlp-pot-provider:2.0.2-deno@sha256:addc137188b8f2be54b17bb0a919a3847cd417d143162e74d2fe9b410e586bcd

FROM ${BGUTIL_IMAGE} AS bgutil

FROM ${BOARDTAPE_IMAGE}

USER root

# The sidecar's /app, owned by root and read-only to everyone else (decision 8).
# It runs on Boardtape's own Deno, /usr/local/bin/deno.
COPY --from=bgutil --chown=0:0 /app /opt/bgutil-ytdlp-pot-provider/app
RUN chmod -R u=rwX,go=rX /opt/bgutil-ytdlp-pot-provider \
 && groupadd --system --gid 1993 bgutil \
 && useradd --system --uid 1993 --gid 1993 --home-dir /nonexistent --no-create-home \
      --shell /usr/sbin/nologin bgutil

# The entrypoint, the options launcher, and the sidecar's licences (decision 11).
COPY --chmod=0755 rootfs/usr/local/bin/boardtape-app-entry /usr/local/bin/boardtape-app-entry
COPY --chmod=u=rwX,go=rX rootfs/opt/boardtape-app/ /opt/boardtape-app/
COPY --chmod=u=rwX,go=rX licenses/ /opt/boardtape/licenses/home-assistant-app/

# App mode (ADR-0023), and the import root: Home Assistant's share folder, which
# config.yaml maps read-only (IMP-1, HA-2). The library is in /media/boardtape.
ENV BOARDTAPE__HOME_ASSISTANT__ENABLED=true \
    BOARDTAPE__IMPORTS__ROOTS='["/share"]'

# tini is PID 1 and signals the whole process group, so a stop reaches the
# server and the sidecar (decision 2). config.yaml sets `init: false`. uvicorn
# ends a clean shutdown by raising SIGTERM again, so the server exits 143 when
# the Supervisor stops the app; -e 143 reports that as 0, which the Supervisor
# reads as stopped rather than failed.
ENTRYPOINT ["tini", "-g", "-e", "143", "--", "/usr/local/bin/boardtape-app-entry"]
CMD ["boardtape", "serve"]
