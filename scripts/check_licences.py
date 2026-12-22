# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check that the app's image ships a licence for everything the sidecar brings.

ADR-0030 decision 11. Run inside the built image, with no network, as CI does:

    docker run --rm --network none --entrypoint python \\
      -v "$PWD/scripts:/check:ro" IMAGE -I /check/check_licences.py

It fails, listing what is missing, when:

- the sidecar's upstream licence or this app's licence folder is missing;
- an npm package in the sidecar's ``node_modules`` has no licence file of its
  own (``LICENSE``, ``LICENCE``, ``COPYING`` or ``NOTICE``, any case or
  suffix) and is not in ``npm/packages.json``, or that entry names a file or
  folder that is not there;
- ``npm/packages.json`` lists a package that is no longer in the image;
- a file in canvas's ``build/Release`` is not in ``canvas-libraries/libraries.json``,
  or its folder there holds no ``copyright`` file.

Standard library only: it runs on the image's own Python.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

APP = Path("/opt/bgutil-ytdlp-pot-provider/app")
HERE = Path("/opt/boardtape/licenses/home-assistant-app")
UPSTREAM = Path("/opt/boardtape/licenses/bgutil-ytdlp-pot-provider/LICENSE")
LICENCE_FILE = re.compile(r"^(licen[cs]e|copying|notice)([.-].*)?$", re.IGNORECASE)


def packages(node_modules: Path) -> dict[str, Path]:
    """Every installed package under ``node_modules``, nested ones included, by name.

    A package is a folder directly in a ``node_modules`` folder (or in an
    ``@scope`` folder there) with a ``package.json``. Folders inside a package
    that only look like one, such as examples, are not packages.
    """
    found: dict[str, Path] = {}
    queue = [node_modules]
    while queue:
        modules = queue.pop()
        for entry in sorted(modules.iterdir()):
            if entry.is_symlink() or not entry.is_dir() or entry.name.startswith("."):
                continue
            candidates = sorted(entry.iterdir()) if entry.name.startswith("@") else [entry]
            for folder in candidates:
                if folder.is_symlink() or not (folder / "package.json").is_file():
                    continue
                name = json.loads((folder / "package.json").read_text("utf-8")).get("name")
                if not isinstance(name, str):
                    continue
                found.setdefault(name, folder)
                if (folder / "node_modules").is_dir():
                    queue.append(folder / "node_modules")
    return found


def has_licence_file(folder: Path) -> bool:
    return any(p.is_file() and LICENCE_FILE.match(p.name) for p in folder.iterdir())


def check(app: Path = APP, here: Path = HERE, upstream: Path = UPSTREAM) -> list[str]:
    problems: list[str] = []
    if not upstream.is_file():
        problems.append(f"the sidecar's licence is missing: {upstream}")
    if not (here / "README.md").is_file():
        problems.append(f"the app's licence folder is missing: {here}")
        return problems

    listed = json.loads((here / "npm" / "packages.json").read_text("utf-8"))
    listed.pop("_comment", None)
    installed = packages(app / "node_modules")
    for name, folder in sorted(installed.items()):
        if has_licence_file(folder):
            continue
        entry = listed.get(name)
        if entry is None:
            problems.append(f"npm package {name} has no licence file, in place or in npm/")
        elif "in_place" in entry and not (folder / entry["in_place"]).is_file():
            problems.append(f"npm package {name}: {entry['in_place']} is not in the package")
        elif "here" in entry and not has_licence_file(here / "npm" / entry["here"]):
            problems.append(f"npm package {name}: npm/{entry['here']} holds no licence file")
    for name in sorted(set(listed) - set(installed)):
        problems.append(f"npm/packages.json lists {name}, which is not in the image")

    libraries = json.loads((here / "canvas-libraries" / "libraries.json").read_text("utf-8"))
    libraries.pop("_comment", None)
    release = app / "node_modules" / "canvas" / "build" / "Release"
    for library in sorted(p.name for p in release.iterdir() if p.is_file()):
        entry = libraries.get(library)
        if entry is None:
            problems.append(
                f"canvas bundles {library}, which canvas-libraries/libraries.json lacks"
            )
        elif entry["here"] is not None:
            notices = here / "canvas-libraries" / entry["here"] / "copyright"
            if not notices.is_file():
                problems.append(f"canvas bundles {library}, but {notices} is missing")
    return problems


def main() -> None:
    problems = check()
    for problem in problems:
        print(f"licence check: {problem}", file=sys.stderr)
    if problems:
        sys.exit(1)
    print("licence check: every package and library has its licence")


if __name__ == "__main__":
    main()
