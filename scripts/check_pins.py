# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check that the app's pins agree with each other and with Boardtape's.

    python3 scripts/check_pins.py [--versions-env PATH]

- ``BOARDTAPE_IMAGE`` in ``boardtape/Dockerfile`` is
  ``ghcr.io/boardtape/boardtape:<version>@sha256:<digest>``, and ``<version>``
  is the app's ``version`` in ``boardtape/config.yaml``.
- ``BGUTIL_IMAGE`` is ``brainicism/bgutil-ytdlp-pot-provider:<tag>@sha256:<digest>``
  with a ``-deno`` tag (ADR-0005).
- With ``--versions-env``, the ``deploy/versions.env`` of the Boardtape commit
  that built ``BOARDTAPE_IMAGE``: its ``BGUTIL_IMAGE_TAG`` is exactly the tag
  and digest of ``BGUTIL_IMAGE``, so the sidecar is the one Boardtape pins for
  the PO-token plugin in that image (ADR-0030 decision 8). CI reads that commit
  from the image's ``org.opencontainers.image.revision`` label.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIGEST = r"sha256:[0-9a-f]{64}"
BOARDTAPE = re.compile(
    r"^ARG BOARDTAPE_IMAGE=ghcr\.io/boardtape/boardtape:"
    rf"(?P<version>[^@\s]+)@(?P<digest>{DIGEST})$",
    re.MULTILINE,
)
BGUTIL = re.compile(
    r"^ARG BGUTIL_IMAGE=brainicism/bgutil-ytdlp-pot-provider:"
    rf"(?P<tag>[^@\s]+)@(?P<digest>{DIGEST})$",
    re.MULTILINE,
)
VERSION = re.compile(r'^version:\s*"?(?P<version>[^"\s]+)"?\s*$', re.MULTILINE)
VERSIONS_ENV = re.compile(rf'^BGUTIL_IMAGE_TAG="(?P<pin>[^"@]+@{DIGEST})"$', re.MULTILINE)


def check(root: Path = ROOT, versions_env: Path | None = None) -> list[str]:
    problems: list[str] = []
    dockerfile = (root / "boardtape" / "Dockerfile").read_text("utf-8")
    config = (root / "boardtape" / "config.yaml").read_text("utf-8")

    boardtape = BOARDTAPE.search(dockerfile)
    bgutil = BGUTIL.search(dockerfile)
    version = VERSION.search(config)
    if boardtape is None:
        problems.append(
            "Dockerfile: no ARG BOARDTAPE_IMAGE="
            "ghcr.io/boardtape/boardtape:<version>@sha256:<digest>"
        )
    if bgutil is None:
        problems.append(
            "Dockerfile: no ARG BGUTIL_IMAGE="
            "brainicism/bgutil-ytdlp-pot-provider:<tag>@sha256:<digest>"
        )
    if version is None:
        problems.append("config.yaml: no version")
    if boardtape and version and boardtape["version"] != version["version"]:
        problems.append(
            f"config.yaml's version {version['version']} "
            f"is not BOARDTAPE_IMAGE's {boardtape['version']}"
        )
    if bgutil and not bgutil["tag"].endswith("-deno"):
        problems.append(f"BGUTIL_IMAGE's tag {bgutil['tag']} is not a -deno tag (ADR-0005)")

    if versions_env is not None and bgutil is not None:
        pinned = VERSIONS_ENV.search(versions_env.read_text("utf-8"))
        ours = f"{bgutil['tag']}@{bgutil['digest']}"
        if pinned is None:
            problems.append(f"{versions_env}: no BGUTIL_IMAGE_TAG")
        elif pinned["pin"] != ours:
            problems.append(
                f"BGUTIL_IMAGE is {ours}, but the Boardtape commit of BOARDTAPE_IMAGE pins "
                f"{pinned['pin']} in deploy/versions.env"
            )
    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--versions-env", type=Path, help="Boardtape's deploy/versions.env")
    args = parser.parse_args()
    problems = check(versions_env=args.versions_env)
    for problem in problems:
        print(f"pin check: {problem}", file=sys.stderr)
    if problems:
        sys.exit(1)
    print("pin check: the pins agree")


if __name__ == "__main__":
    main()
