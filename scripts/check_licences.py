# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check that the app's image ships a licence for everything the sidecar brings.

ADR-0030 decision 11, and the product owner's decision on
Boardtape/boardtape#383 (option b). Run inside the built image, with no
network, as CI does on amd64 and on arm64:

    docker run --rm --network none --entrypoint python \\
      -v "$PWD/scripts:/check:ro" IMAGE -I /check/check_licences.py

It fails, listing what is wrong, when:

- the sidecar's upstream licence or this app's licence folder is missing;
- an npm package in the sidecar's ``node_modules`` has no licence file of its
  own (``LICENSE``, ``LICENCE``, ``COPYING`` or ``NOTICE``, any case or
  suffix) and is not in ``npm/packages.json``, or that entry names a file or
  folder that is not there;
- ``npm/packages.json`` lists a package that is no longer in the image;
- a package that ``npm/packages.json`` records with ``embedded`` code is not
  the recorded version, one of its recorded files is missing or not byte for
  byte the file recorded, or a notice it names is missing
  (:func:`check_embedded`);
- ``canvas-libraries/libraries.json`` is incomplete for either architecture
  (:func:`check_records`);
- on the architecture it runs on: canvas is not the version recorded, a file
  in canvas's ``build/Release`` is not recorded, is not byte for byte the file
  recorded (its SHA-256), or a recorded file is missing; or a notice that a
  library keeps in place in ``node_modules`` is not there;
- a file in the licence folder has a name that GitHub's dependency graph reads
  as a manifest, such as ``Cargo.lock`` (:func:`check_manifest_names`, part of
  :func:`check_records`).

``python3 -I scripts/check_licences.py --records-only`` checks only the
records, outside the image; the scripts' tests run it on the repository.

Standard library only: it runs on the image's own Python.
"""

from __future__ import annotations

import hashlib
import json
import platform
import re
import sys
from pathlib import Path

APP = Path("/opt/bgutil-ytdlp-pot-provider/app")
HERE = Path("/opt/boardtape/licenses/home-assistant-app")
UPSTREAM = Path("/opt/boardtape/licenses/bgutil-ytdlp-pot-provider/LICENSE")
LICENCE_FILE = re.compile(r"^(licen[cs]e|copying|notice)([.-].*)?$", re.IGNORECASE)
ARCHES = ("amd64", "arm64")
MACHINES = {"x86_64": "amd64", "aarch64": "arm64", "arm64": "arm64"}
SHA256 = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
URL = re.compile(r"^https?://\S+$")
COMMON = "common-licenses"
#: File names that GitHub's dependency graph, and so Dependabot, read as a
#: project's manifest or lock file. A notice kept under one of these names is
#: scanned as if the app built from it (Boardtape/boardtape#437), so a notice
#: such as librsvg's Cargo.lock is kept under another name, Cargo.lock.txt.
MANIFESTS = frozenset(
    {
        "Cargo.lock",
        "Cargo.toml",
        "package.json",
        "package-lock.json",
        "npm-shrinkwrap.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "go.mod",
        "go.sum",
        "requirements.txt",
        "Pipfile",
        "Pipfile.lock",
        "pyproject.toml",
        "setup.py",
        "poetry.lock",
        "uv.lock",
        "Gemfile",
        "Gemfile.lock",
        "composer.json",
        "composer.lock",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "packages.config",
        "mix.lock",
        "pubspec.lock",
        "Package.resolved",
    }
)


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


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _text(value: object) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _texts(value: object, *, empty: bool = True) -> bool:
    return (
        isinstance(value, list) and (empty or len(value) > 0) and all(_text(item) for item in value)
    )


def _inside(folder: Path, rel: str) -> Path | None:
    """``folder / rel`` if ``rel`` stays inside ``folder``."""
    if rel.startswith("/") or ".." in Path(rel).parts:
        return None
    return folder / rel


def _check_library(name: str, entry: object, folder: Path, common: dict) -> list[str]:
    where = f"libraries.json: library {name}"
    if not isinstance(entry, dict):
        return [f"{where} is not an object"]
    problems: list[str] = []
    for key in ("project", "version", "built_by", "recipe"):
        if not _text(entry.get(key)):
            problems.append(f"{where} has no {key}")
    if not _texts(entry.get("licences"), empty=False):
        problems.append(f"{where} names no licence grants")
    sources = entry.get("source")
    if not isinstance(sources, list) or not sources:
        problems.append(f"{where} has no source archive")
    else:
        for source in sources:
            if not (
                isinstance(source, dict)
                and URL.match(str(source.get("url", "")))
                and SHA256.match(str(source.get("sha256", "")))
                and _text(source.get("checked"))
            ):
                problems.append(f"{where}: a source needs a url, a sha256 and how it was checked")
    for key in ("embedded", "unresolved"):
        if not _texts(entry.get(key, None)):
            problems.append(f"{where}: {key} must be a list of text (it may be empty)")
    notices = entry.get("notices")
    in_place = entry.get("notices_in_place", [])
    if not _texts(notices) or not _texts(in_place):
        problems.append(f"{where}: notices and notices_in_place must be lists of paths")
        return problems
    if not notices and not in_place:
        problems.append(f"{where} names no notices")
    if notices and not (folder / name).is_dir():
        problems.append(f"{where}: its notice folder canvas-libraries/{name} is missing")
    for rel in notices:
        path = _inside(folder / name, rel)
        if path is None or not path.is_file() or path.stat().st_size == 0:
            problems.append(f"{where}: canvas-libraries/{name}/{rel} is missing or empty")
    for text in entry.get("common_licences", []):
        if text not in common:
            problems.append(f"{where}: {text} is not in common_licences")
        elif not (folder / COMMON / text).is_file():
            problems.append(f"{where}: canvas-libraries/{COMMON}/{text} is missing")
    return problems


def _check_embedded_entry(name: str, entry: dict, here: Path) -> list[str]:
    where = f"npm/packages.json: {name}"
    problems: list[str] = []
    if not _text(entry.get("version")):
        problems.append(f"{where} records embedded code but no version")
    files = entry.get("files")
    if not isinstance(files, dict) or not files:
        problems.append(f"{where} records embedded code but no files")
        files = {}
    for rel, digest in files.items():
        if not (isinstance(digest, str) and SHA256.match(digest)) or _inside(Path(), rel) is None:
            problems.append(f"{where}: file {rel} needs a path inside the package and a sha256")
    folder = here / "npm" / str(entry.get("here", ""))
    embedded = entry["embedded"]
    if not isinstance(embedded, list) or not embedded:
        return [*problems, f"{where}: embedded must be a list of records"]
    for record in embedded:
        if not isinstance(record, dict) or not all(
            _text(record.get(key)) for key in ("name", "release", "licence")
        ):
            problems.append(f"{where}: an embedded record needs a name, a release and a licence")
            continue
        label = f"{where}: embedded {record['name']}"
        if not _texts(record.get("in"), empty=False) or not set(record["in"]) <= set(files):
            problems.append(f"{label} must name the recorded files it is in")
        if not _texts(record.get("notices"), empty=False):
            problems.append(f"{label} names no notices")
            continue
        for rel in record["notices"]:
            path = _inside(folder, rel)
            if path is None or not path.is_file() or path.stat().st_size == 0:
                problems.append(f"{label}: npm/{entry.get('here')}/{rel} is missing or empty")
    return problems


def check_embedded(here: Path, installed: dict[str, Path] | None = None) -> list[str]:
    """The records of code compiled into npm packages' files, in ``npm/packages.json``.

    With ``installed`` (the image's packages), also that each recorded package
    is the version recorded and that its recorded files are byte for byte the
    files recorded.
    """
    listed = json.loads((here / "npm" / "packages.json").read_text("utf-8"))
    problems: list[str] = []
    for name, entry in sorted(listed.items()):
        if not isinstance(entry, dict) or "embedded" not in entry:
            continue
        found = _check_embedded_entry(name, entry, here)
        problems += found
        if found or installed is None or name not in installed:
            continue
        folder = installed[name]
        version = json.loads((folder / "package.json").read_text("utf-8")).get("version")
        if version != entry["version"]:
            problems.append(
                f"npm package {name} is {version}, not {entry['version']} as recorded: "
                "record what its files embed again"
            )
            continue
        for rel, digest in sorted(entry["files"].items()):
            path = folder / rel
            if not path.is_file():
                problems.append(f"npm package {name}: recorded file {rel} is missing")
            elif sha256(path) != digest:
                problems.append(f"npm package {name}: {rel} is not the file recorded")
    return problems


def check_records(here: Path) -> list[str]:
    """Check ``canvas-libraries/libraries.json`` for both architectures."""
    folder = here / "canvas-libraries"
    try:
        records = json.loads((folder / "libraries.json").read_text("utf-8"))
    except (OSError, ValueError) as error:
        return [f"canvas-libraries/libraries.json cannot be read: {error}"]
    problems: list[str] = []
    canvas = records.get("canvas", {})
    if not _text(canvas.get("version")) or not _text(canvas.get("evidence")):
        problems.append("libraries.json: canvas needs a version and its evidence")
    recipe = records.get("recipe", {})
    if not COMMIT.match(str(recipe.get("commit", ""))):
        problems.append("libraries.json: the recipe needs its commit")
    files = recipe.get("files", {})
    if not files or not all(
        isinstance(f, dict)
        and URL.match(str(f.get("url", "")))
        and SHA256.match(str(f.get("sha256", "")))
        for f in files.values()
    ):
        problems.append("libraries.json: each recipe file needs a url and a sha256")
    common = records.get("common_licences", {})
    for text in common:
        if not text.startswith("_") and not (folder / COMMON / text).is_file():
            problems.append(f"libraries.json: canvas-libraries/{COMMON}/{text} is missing")
    libraries = records.get("libraries", {})
    for name, entry in sorted(libraries.items()):
        problems += _check_library(name, entry, folder, common)
    used: set[str] = set()
    for arch in ARCHES:
        asset = canvas.get("release_assets", {}).get(arch, {})
        if not URL.match(str(asset.get("url", ""))) or not SHA256.match(
            str(asset.get("sha256", ""))
        ):
            problems.append(
                f"libraries.json: canvas's {arch} release asset needs a url and a sha256"
            )
        builder = recipe.get("builders", {}).get(arch, {})
        if not _text(builder.get("image")) or not DIGEST.match(str(builder.get("digest", ""))):
            problems.append(f"libraries.json: the {arch} builder image needs its image and digest")
        bundled = records.get("files", {}).get(arch)
        if not isinstance(bundled, dict) or not bundled:
            problems.append(f"libraries.json: no files are recorded for {arch}")
            continue
        for file, entry in sorted(bundled.items()):
            where = f"libraries.json: {arch} {file}"
            if not isinstance(entry, dict):
                problems.append(f"{where} is not an object")
                continue
            if entry.get("library") not in libraries:
                problems.append(f"{where} names no recorded library")
            else:
                used.add(entry["library"])
            if not SHA256.match(str(entry.get("sha256", ""))):
                problems.append(f"{where} has no sha256")
            if not _text(entry.get("evidence")):
                problems.append(f"{where} gives no evidence for its release")
    for name in sorted(set(libraries) - used):
        problems.append(f"libraries.json: library {name} is recorded but no file is")
    if folder.is_dir():
        for child in sorted(p.name for p in folder.iterdir() if p.is_dir()):
            if child != COMMON and child not in libraries:
                problems.append(f"canvas-libraries/{child} is not a recorded library's folder")
    if not _texts(records.get("unresolved")):
        problems.append("libraries.json: unresolved must be a list of text (it may be empty)")
    return problems + check_manifest_names(here)


def check_manifest_names(here: Path) -> list[str]:
    """No file in the licence folder has a name the dependency graph reads as a manifest."""
    return [
        f"{path.relative_to(here)} has a manifest's name, which GitHub's dependency graph "
        f"reads as a project: keep it as {path.name}.txt"
        for path in sorted(here.rglob("*"))
        if path.is_file() and path.name in MANIFESTS
    ]


def check_image(app: Path, here: Path, arch: str) -> list[str]:
    """Check the image's canvas files against the records for ``arch``."""
    try:
        records = json.loads((here / "canvas-libraries" / "libraries.json").read_text("utf-8"))
    except (OSError, ValueError):
        return []  # check_records has said so
    problems: list[str] = []
    canvas = app / "node_modules" / "canvas"
    version = json.loads((canvas / "package.json").read_text("utf-8")).get("version")
    if version != records.get("canvas", {}).get("version"):
        problems.append(
            f"canvas is {version} in the image, but libraries.json records "
            f"{records.get('canvas', {}).get('version')}"
        )
    recorded = records.get("files", {}).get(arch, {})
    release = canvas / "build" / "Release"
    present = sorted(p.name for p in release.iterdir() if p.is_file())
    for file in present:
        entry = recorded.get(file)
        if entry is None:
            problems.append(
                f"canvas bundles {file} on {arch}, which canvas-libraries/libraries.json lacks"
            )
        elif sha256(release / file) != entry.get("sha256"):
            problems.append(
                f"canvas's {file} on {arch} is not the file libraries.json records "
                "(its SHA-256 differs)"
            )
    for file in sorted(set(recorded) - set(present)):
        problems.append(f"libraries.json records {file} on {arch}, which the image lacks")
    libraries = records.get("libraries", {})
    for name in sorted({entry.get("library") for entry in recorded.values()}):
        for rel in libraries.get(name, {}).get("notices_in_place", []):
            if not (app / rel).is_file():
                problems.append(f"library {name}: its notice {rel} is not in the image")
    return problems


def check(
    app: Path = APP, here: Path = HERE, upstream: Path = UPSTREAM, arch: str | None = None
) -> list[str]:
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
    problems += check_embedded(here, installed)

    problems += check_records(here)
    if arch is None:
        arch = MACHINES.get(platform.machine(), platform.machine())
    if arch not in ARCHES:
        problems.append(f"the image's architecture, {arch}, has no records")
    else:
        problems += check_image(app, here, arch)
    return problems


def main() -> None:
    if sys.argv[1:] == ["--records-only"]:
        here = Path(__file__).resolve().parent.parent / "boardtape" / "licenses"
        problems = check_records(here) + check_embedded(here)
        done = (
            "licence check: the canvas library records are complete for amd64 and arm64, "
            "and the npm packages' embedded code is recorded"
        )
    else:
        problems = check()
        done = "licence check: every package and library has its licence"
    for problem in problems:
        print(f"licence check: {problem}", file=sys.stderr)
    if problems:
        sys.exit(1)
    print(done)


if __name__ == "__main__":
    main()
