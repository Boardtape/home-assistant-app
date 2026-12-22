# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Rebuild the records of the libraries that the sidecar's canvas bundles.

    python3 -I scripts/canvas_inventory.py fetch   [--work DIR] [--offline] [--dry-run]
    python3 -I scripts/canvas_inventory.py notices [--work DIR] [--out DIR]
    python3 -I scripts/canvas_inventory.py records [--work DIR] [--out DIR]
    python3 -I scripts/canvas_inventory.py compare FILE FILE

A research tool that a person runs by hand when the sidecar's canvas changes
(boardtape/licenses/README.md, "When the sidecar's canvas changes"). Neither CI
nor the app's build runs it; tests/test_scripts.py checks that no workflow
names it.

``boardtape/licenses/canvas-libraries/libraries.json`` is its input: a person
edits it first for the new releases, with their source archives' URLs and
checksums as the publishers give them. Then:

- ``fetch`` downloads into ``--work``, a folder outside the repository, what
  the records name: every source archive, checked against its recorded
  SHA-256 and unpacked; the recipe's files; the SPDX licence texts; and, with
  Docker, canvas's ``build/Release`` from the sidecar image that
  ``boardtape/Dockerfile`` pins, for each architecture, and the Rust
  toolchain's notices from each builder image. A file already in ``--work``
  with the recorded checksum is not downloaded again. ``--offline`` downloads
  and pulls nothing, and fails if anything is missing. ``--dry-run`` only says
  what it would do.
- ``notices`` writes each library's notice folder from the unpacked sources,
  as its ``notices`` list in the records names them, and the SPDX texts in
  ``common-licenses``. The other texts in ``common-licenses`` came from Debian
  12's ``base-files`` and are left as they are. ``EMBEDDED`` below says which
  source files' notices go into each ``embedded-notices.txt``: update it with
  the releases. A notice whose name GitHub's dependency graph reads as a
  manifest is written under another name (``KEPT_AS``), as librsvg's
  ``Cargo.lock`` is written as ``Cargo.lock.txt``.
- ``records`` brings the file and recipe checksums in the records up to date
  from ``--work``, and fails on a bundled file that has no record yet.
- ``compare`` hashes the code and data sections of two ELF files, the
  comparison README.md describes for tying a bundled file to its builder.

Then ``python3 -I scripts/check_licences.py --records-only`` checks the result.
The evidence for each release (version functions, the comparison with the
builder images and with Debian's packages) is still checked by hand, as
README.md says.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LIBRARIES = REPO / "boardtape" / "licenses" / "canvas-libraries"
DOCKERFILE = REPO / "boardtape" / "Dockerfile"
WORK = Path(tempfile.gettempdir()) / "boardtape-canvas-inventory"
ARCHES = ("amd64", "arm64")
RELEASE = "/app/node_modules/canvas"
SPDX = re.compile(r"^SPDX license-list-data (v[\d.]+), (text/[\w.+-]+\.txt)$")
SPDX_RAW = "https://raw.githubusercontent.com/spdx/license-list-data/{tag}/{path}"
USER_AGENT = "boardtape-canvas-inventory"
RUST_DOCS = "/root/.rustup/toolchains/*/share/doc/rust"


class Failure(Exception):
    """A step that cannot go on; its message says why."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(out: Path) -> dict:
    return json.loads((out / "libraries.json").read_text("utf-8"))


def sidecar_image() -> str:
    match = re.search(r"^ARG BGUTIL_IMAGE=(\S+)$", DOCKERFILE.read_text("utf-8"), re.M)
    if not match:
        raise Failure(f"no BGUTIL_IMAGE in {DOCKERFILE}")
    return match.group(1)


# --- fetch -------------------------------------------------------------------


@dataclass
class Plan:
    work: Path
    offline: bool
    dry_run: bool

    def say(self, text: str) -> None:
        print(("would " if self.dry_run else "") + text)

    def download(self, url: str, target: Path, expected: str | None = None) -> None:
        if target.is_file() and (expected is None or sha256(target) == expected):
            return
        if self.offline:
            raise Failure(f"{target} is missing, and --offline downloads nothing ({url})")
        self.say(f"download {url} to {target}")
        if self.dry_run:
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        partial = target.with_name(target.name + ".part")
        with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as out:
            shutil.copyfileobj(response, out)
        partial.replace(target)
        if expected is not None and sha256(target) != expected:
            raise Failure(
                f"{url}: its SHA-256 is {sha256(target)}, but the records say {expected}. "
                "If the release changed, check the publisher's checksum and update "
                "libraries.json first."
            )

    def docker(self, *args: str) -> None:
        self.say("run docker " + " ".join(args))
        if not self.dry_run:
            subprocess.run(["docker", *args], check=True)


def source_name(source: dict) -> str:
    """The file name a source is kept under: its own, or the URL's last part."""
    return source.get("file") or source["url"].rstrip("/").rsplit("/", 1)[-1]


def unpack(folder: Path, names: list[str]) -> None:
    """Unpack a library's archives into folder/tree, once."""
    tree = folder / "tree"
    if tree.is_dir():
        return
    partial = folder / "tree.part"
    shutil.rmtree(partial, ignore_errors=True)
    partial.mkdir()
    for name in names:
        path = folder / name
        if tarfile.is_tarfile(path):
            with tarfile.open(path) as archive:
                archive.extractall(partial, filter="data")
        elif name.endswith(".diff.gz"):
            copyright = debian_copyright_from_diff(gzip.decompress(path.read_bytes()))
            (partial / "debian").mkdir(exist_ok=True)
            (partial / "debian" / "copyright").write_bytes(copyright)
    partial.replace(tree)


def debian_copyright_from_diff(diff: bytes) -> bytes:
    """debian/copyright as a Debian .diff.gz adds it."""
    lines = diff.split(b"\n")
    start = next(
        (i for i, line in enumerate(lines) if re.match(rb"^\+\+\+ \S+/debian/copyright$", line)),
        None,
    )
    if start is None:
        raise Failure("the Debian diff adds no debian/copyright")
    hunk = re.match(rb"^@@ -0,0 \+1,(\d+) @@", lines[start + 1])
    if not hunk:
        raise Failure("the Debian diff's debian/copyright is not one new file")
    count, out, i = int(hunk.group(1)), [], start + 2
    while len(out) < count:
        line = lines[i]
        i += 1
        if line.startswith(b"+"):
            out.append(line[1:])
        elif not line.startswith(b"\\"):
            raise Failure("the Debian diff's debian/copyright hunk is cut short")
    return b"\n".join(out) + b"\n"


def fetch(work: Path, out: Path, *, offline: bool, dry_run: bool) -> None:
    records = load(out)
    plan = Plan(work, offline, dry_run)

    for name, library in records["libraries"].items():
        folder = work / "sources" / name
        names = []
        for source in library["source"]:
            if source.get("download") is False:
                continue
            target = folder / source_name(source)
            plan.download(source["url"], target, source["sha256"])
            names.append(target.name)
        if library["notices"] and not dry_run:
            unpack(folder, names)

    for rel, entry in records["recipe"]["files"].items():
        plan.download(entry["url"], work / "recipe" / rel)

    for name, origin in records["common_licences"].items():
        spdx = SPDX.match(origin) if name != "_comment" else None
        if spdx:
            url = SPDX_RAW.format(tag=spdx.group(1), path=spdx.group(2))
            plan.download(url, work / "spdx" / name)

    image = sidecar_image()
    pull = ["--pull", "never"] if offline else []
    for arch in ARCHES:
        target = work / "image" / arch
        if (target / "build" / "Release").is_dir():
            continue
        name = f"boardtape-canvas-inventory-{arch}"
        if not dry_run:
            shutil.rmtree(target, ignore_errors=True)
            target.mkdir(parents=True)
        plan.docker("create", *pull, "--platform", f"linux/{arch}", "--name", name, image)
        try:
            plan.docker("cp", f"{name}:{RELEASE}/.", str(target))
        finally:
            plan.docker("rm", "-f", name)

    for arch, builder in records["recipe"]["builders"].items():
        target = work / "rust" / builder["rust"]
        if target.is_dir():
            continue
        if not dry_run:
            target.mkdir(parents=True)
        copy = (
            f"cp -r {RUST_DOCS}/COPYRIGHT* {RUST_DOCS}/LICENSE* /out/ 2>/dev/null; "
            f"cp -r {RUST_DOCS}/licenses /out/ 2>/dev/null; true"
        )
        plan.docker(
            "run", "--rm", *pull, "--network", "none", "--platform", f"linux/{arch}",
            "--entrypoint", "sh", "-v", f"{target}:/out",
            f"{builder['image'].split(':')[0]}@{builder['digest']}", "-c", copy,
        )  # fmt: skip
    print("fetched into", work)


# --- notices -----------------------------------------------------------------

INTRO = (
    "Notices of code embedded in {lib}, copied verbatim from the opening comment of each\n"
    "file named, in {archive}. Each of these files is compiled into {files}.\n"
)
LIBXML2_FILES = ("hash.c", "list.c", "dict.c", "trio.c", "triostr.c", "trionan.c")


@dataclass
class Embedded:
    """Which files' notices an embedded-notices.txt copies, and what it says first."""

    lib: str
    archive: str
    files: str
    blocks: list[tuple[str, str | None]]
    note: str = ""
    # GLib's xdgmime files under the Academic Free License, found in the tree.
    afl_glob: str | None = None


CAIRO_MIT = [
    "src/cairo-clip-tor-scan-converter.c",
    "src/cairo-freelist.c",
    "src/cairo-freelist-private.h",
    "src/cairo-freelist-type-private.h",
    "src/cairo-mono-scan-converter.c",
    "src/cairo-pattern.c",
    "src/cairo-spans.c",
    "src/cairo-spans-private.h",
    "src/cairo-time.c",
    "src/cairo-time-private.h",
    "src/cairo-tor-scan-converter.c",
    "src/cairo-tor22-scan-converter.c",
]
UNICODE = "../common-licenses/Unicode-DFS-2016"

EMBEDDED = {
    "cairo-1.16.0": Embedded(
        "cairo 1.16.0",
        "cairo-1.16.0.tar.xz",
        "libcairo.so.2",
        [(rel, "Copyright") for rel in CAIRO_MIT],
        "These files carry terms other than, or beside, cairo's LGPL-2.1 or MPL-1.1\n"
        '(cairo\'s COPYING: "Some files are available under more liberal terms").\n',
    ),
    "glib-2.67.1": Embedded(
        "GLib 2.67.1",
        "glib-2.67.1.tar.xz",
        "libglib-2.0.so.0 (gutils.c, gchecksum.c, valgrind.h) or libgio-2.0.so.0\n(gio/xdgmime)",
        [
            ("glib/gutils.c", "Permission is hereby granted"),
            ("glib/gchecksum.c", "public domain"),
            ("glib/valgrind.h", None),
        ],
        "GLib's Unicode tables (glib/gunichartables.h and the other generated tables)\n"
        "are generated from the Unicode Character Database 13.0.0\n"
        '(G_UNICODE_DATA_VERSION "13.0.0"); the Unicode data files\' terms are in\n'
        f"{UNICODE}. The xdgmime files are offered under the\n"
        "Academic Free License 2.0 (../common-licenses/AFL-2.0) or the LGPL. GLib's own\n"
        "copy of PCRE (glib/pcre) is not compiled in: libglib-2.0.so.0 links the separate\n"
        "PCRE 8.44 (libpcre.so.1).\n",
        afl_glob="gio/xdgmime/*.[ch]",
    ),
    "pango-1.48.0": Embedded(
        "Pango 1.48.0",
        "pango-1.48.0.tar.xz",
        "libpango-1.0.so.0",
        [
            ("pango/pango-script.c", None),
            ("pango/pango-emoji-table.h", "Unicode"),
            ("pango/pango-break-table.h", "Unicode"),
        ],
        f"The two tables are generated from Unicode data files, whose terms are in\n{UNICODE}.\n",
    ),
    "expat-2.2.10": Embedded(
        "Expat 2.2.10", "expat-2.2.10.tar.gz", "libexpat.so.1", [("lib/siphash.h", None)]
    ),
    "libffi-3.3": Embedded(
        "libffi 3.3", "libffi-3.3.tar.gz", "libffi.so.7", [("src/dlmalloc.c", None)]
    ),
    "fontconfig-2.13.1": Embedded(
        "Fontconfig 2.13.1",
        "fontconfig-2.13.1.tar.bz2",
        "libfontconfig.so.1",
        [("src/ftglue.c", None)],
    ),
    "freetype-2.10.4": Embedded(
        "FreeType 2.10.4",
        "freetype-2.10.4.tar.gz",
        "libfreetype.so.6",
        [
            ("src/base/fthash.c", "Permission is hereby"),
            ("include/freetype/internal/fthash.h", "Permission is hereby"),
        ],
        "The BDF and PCF drivers' terms are in src/bdf/README and src/pcf/README beside\n"
        "this file. FreeType's own copy of zlib (src/gzip) is not compiled in:\n"
        "libfreetype.so.6 links zlib (libz.so.1).\n",
    ),
    "harfbuzz-2.7.4": Embedded(
        "HarfBuzz 2.7.4",
        "harfbuzz-2.7.4.tar.xz",
        "libharfbuzz.so.0",
        [("src/hb-ucd.cc", None)],
        "HarfBuzz's Unicode tables are generated from Unicode data files, whose terms\n"
        f"are in {UNICODE}.\n",
    ),
    "libxml2-2.9.10": Embedded(
        "libxml2 2.9.10",
        "libxml2-2.9.10.tar.gz",
        "libxml2.so.2",
        [*((rel, None) for rel in LIBXML2_FILES), ("timsort.h", "Permission is hereby")],
        "libxml2's Copyright file: \"Except where otherwise noted in the source code\n"
        "(e.g. the files hash.c, list.c and the trio files, which are covered by a\n"
        'similar licence but with different Copyright notices)".\n',
    ),
    "libxml2-2.9.4+dfsg1-7+deb10u6": Embedded(
        "libxml2 2.9.4",
        "libxml2_2.9.4+dfsg1.orig.tar.xz",
        "libxml2.so.2",
        [(rel, None) for rel in LIBXML2_FILES],
    ),
}

CRATE_LICENCE = re.compile(r"(?i)^(licen[cs]e|copying|copyright|notice|unlicense)")


def block(root: Path, rel: str, pattern: str | None) -> str:
    """The comment block that holds pattern (or the file's first), verbatim."""
    lines = (root / rel).read_text("utf-8", errors="replace").splitlines()
    if pattern:
        hit = next(i for i, line in enumerate(lines) if re.search(pattern, line))
    else:
        hit = next(
            i for i, line in enumerate(lines) if "/*" in line or line.lstrip().startswith("//")
        )
    if lines[hit].lstrip().startswith(("//", "#")):
        mark = "//" if lines[hit].lstrip().startswith("//") else "#"
        start = hit
        while start > 0 and lines[start - 1].lstrip().startswith(mark):
            start -= 1
        end = hit
        while end + 1 < len(lines) and lines[end + 1].lstrip().startswith(mark):
            end += 1
    else:
        start = hit
        while "/*" not in lines[start]:
            start -= 1
        end = hit
        while "*/" not in lines[end]:
            end += 1
    body = "\n".join(lines[start : end + 1])
    return f"---- {rel}, lines {start + 1} to {end + 1} ----\n{body}\n"


def embedded_notices(spec: Embedded, root: Path) -> str:
    blocks = list(spec.blocks)
    if spec.afl_glob:
        blocks += [
            (str(path.relative_to(root)), "Academic Free")
            for path in sorted(root.glob(spec.afl_glob), key=lambda p: str(p.relative_to(root)))
            if "Academic Free" in path.read_text("utf-8", errors="replace")
        ]
    title = INTRO.format(lib=spec.lib, archive=spec.archive, files=spec.files) + spec.note
    return "\n".join([title.rstrip() + "\n", *(block(root, rel, pat) for rel, pat in blocks)])


def crates(root: Path, folder: Path) -> None:
    """Copy each vendored crate's licence files and list the crates."""
    rows = []
    for crate in sorted((root / "vendor").iterdir()):
        toml = (crate / "Cargo.toml").read_text("utf-8", errors="replace")

        def field(key: str, toml: str = toml) -> str | None:
            match = re.search(rf'^{key} = "([^"]+)"', toml, re.M)
            return match.group(1) if match else None

        files = sorted(
            p.name for p in crate.iterdir() if p.is_file() and CRATE_LICENCE.match(p.name)
        )
        for name in files:
            target = folder / "vendor" / crate.name / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(crate / name, target)
        licence_file = field("license-file")
        declared = field("license") or (f"license-file {licence_file}" if licence_file else "none")
        listed = " ".join(files) or "(no licence file in the crate)"
        rows.append(f"{field('name')}\t{field('version')}\t{declared}\t{listed}")
    (folder / "vendor" / "crates.tsv").write_text(
        "crate\tversion\tlicence declared in its Cargo.toml\t"
        "licence files copied beside this file\n" + "\n".join(rows) + "\n",
        "utf-8",
    )


def source_root(tree: Path) -> Path:
    """The unpacked release's own folder, beside Debian's debian/ if there is one."""
    tops = [p for p in tree.iterdir() if p.name != "debian"]
    if len(tops) != 1 or not tops[0].is_dir():
        raise Failure(f"{tree} holds no single unpacked release")
    return tops[0]


#: Notices kept under another name than their file in the source: the records
#: name the kept file, and this gives the source's. A file named Cargo.lock in
#: the app's repository is read by GitHub's dependency graph and Dependabot as
#: a Rust project (Boardtape/boardtape#437); scripts/check_licences.py fails on
#: such a name.
KEPT_AS = {"Cargo.lock.txt": "Cargo.lock"}


def notices(work: Path, out: Path) -> None:
    records = load(out)
    for name, library in records["libraries"].items():
        if not library["notices"]:
            continue
        tree = work / "sources" / name / "tree"
        if not tree.is_dir():
            raise Failure(f"{tree} is missing: run fetch first")
        root = source_root(tree) if any(p.name != "debian" for p in tree.iterdir()) else tree
        folder = out / name
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        for rel in library["notices"]:
            target = folder / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if rel == "embedded-notices.txt":
                if name not in EMBEDDED:
                    raise Failure(f"{name} names embedded-notices.txt, but EMBEDDED has no entry")
                target.write_text(embedded_notices(EMBEDDED[name], root), "utf-8")
            elif rel == "debian-copyright":
                shutil.copyfile(tree / "debian" / "copyright", target)
            elif rel == "debian-patches.txt":
                series = (tree / "debian" / "patches" / "series").read_text("utf-8")
                target.write_text(series, "utf-8")
            elif rel == "vendor/crates.tsv":
                crates(root, folder)
            elif rel.startswith("rust-"):
                # The toolchain's notices, whole: COPYRIGHT.html, the whole
                # toolchain's, is left out (README.md).
                version = rel.split("/")[0].removeprefix("rust-")
                shutil.copytree(
                    work / "rust" / version,
                    folder / f"rust-{version}",
                    ignore=shutil.ignore_patterns("COPYRIGHT.html"),
                    dirs_exist_ok=True,
                )
            else:
                shutil.copyfile(root / KEPT_AS.get(rel, rel), target)
        print("wrote", folder.relative_to(out.parent) if out.parent in folder.parents else folder)
    for name, origin in records["common_licences"].items():
        if name != "_comment" and SPDX.match(origin):
            shutil.copyfile(work / "spdx" / name, out / "common-licenses" / name)


# --- records -----------------------------------------------------------------


def records(work: Path, out: Path) -> None:
    data = load(out)
    problems = []
    for arch in ARCHES:
        image = work / "image" / arch
        version = json.loads((image / "package.json").read_text("utf-8"))["version"]
        if version != data["canvas"]["version"]:
            problems.append(
                f"canvas is {version} in the {arch} image, but the records say "
                f"{data['canvas']['version']}"
            )
        recorded = data["files"][arch]
        found = {p.name: p for p in sorted((image / "build" / "Release").iterdir())}
        for name in sorted(set(recorded) - set(found)):
            print(f"{arch}: {name} is no longer bundled; its record is removed")
            del recorded[name]
        for name, path in found.items():
            if name not in recorded:
                problems.append(
                    f"{arch}: {name} is bundled but has no record: add its library and evidence"
                )
                continue
            recorded[name]["sha256"] = sha256(path)
        data["files"][arch] = dict(sorted(recorded.items()))
    for rel, entry in data["recipe"]["files"].items():
        entry["sha256"] = sha256(work / "recipe" / rel)
    if problems:
        raise Failure("\n".join(problems))
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    (out / "libraries.json").write_text(text, "utf-8")
    print("wrote", out / "libraries.json")


# --- compare -----------------------------------------------------------------

SECTIONS = (".text", ".rodata", ".data", ".dynsym", ".dynstr", ".eh_frame", ".gnu.version_d")


def sections(path: Path) -> dict[str, str]:
    """SHA-256 of each code and data section of a 64-bit little-endian ELF file."""
    data = path.read_bytes()
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        raise Failure(f"{path} is not a 64-bit little-endian ELF file")
    (offset,) = struct.unpack_from("<Q", data, 0x28)
    size, count, names = struct.unpack_from("<HHH", data, 0x3A)
    headers = [struct.unpack_from("<IIQQQQIIQQ", data, offset + i * size) for i in range(count)]
    strings = headers[names][4]
    found = {}
    for header in headers:
        name = data[strings + header[0] : data.index(b"\0", strings + header[0])].decode()
        if name in SECTIONS and header[1] != 8:  # SHT_NOBITS holds no bytes
            found[name] = hashlib.sha256(data[header[4] : header[4] + header[5]]).hexdigest()
    return found


def compare(first: Path, second: Path) -> bool:
    a, b = sections(first), sections(second)
    for name in sorted(set(a) | set(b)):
        same = a.get(name) == b.get(name)
        print(f"{name:16} {'same' if same else 'DIFFERENT'}")
    return all(a.get(name) == b.get(name) for name in (".text", ".rodata", ".data", ".eh_frame"))


# --- command line ------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Rebuild the canvas library records, by hand (see the module's docstring)."
    )
    steps = parser.add_subparsers(dest="step", required=True)
    for step, text in (
        ("fetch", "download and unpack what the records name, into --work"),
        ("notices", "write the notice folders from --work"),
        ("records", "update the file and recipe checksums in libraries.json from --work"),
    ):
        sub = steps.add_parser(step, help=text)
        sub.add_argument(
            "--work",
            type=Path,
            default=WORK,
            help=f"the folder for downloads, outside the repository (default {WORK})",
        )
        sub.add_argument(
            "--out",
            type=Path,
            default=LIBRARIES,
            help="the canvas-libraries folder (default: this repository's)",
        )
        if step == "fetch":
            sub.add_argument("--offline", action="store_true", help="download and pull nothing")
            sub.add_argument("--dry-run", action="store_true", help="only say what it would do")
    sub = steps.add_parser("compare", help="compare the code and data sections of two ELF files")
    sub.add_argument("files", type=Path, nargs=2)
    args = parser.parse_args(argv)

    try:
        if args.step == "compare":
            return 0 if compare(*args.files) else 1
        work = args.work.resolve()
        if work == REPO or REPO in work.parents:
            raise Failure(f"--work must be outside the repository, not {work}")
        if args.step == "fetch":
            fetch(work, args.out, offline=args.offline, dry_run=args.dry_run)
        elif args.step == "notices":
            notices(work, args.out)
        else:
            records(work, args.out)
    except Failure as failure:
        print(f"canvas inventory: {failure}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
