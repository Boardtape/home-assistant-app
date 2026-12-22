# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A library that canvas bundles, replaced as boardtape/licenses/README.md says.

The product owner's decision on Boardtape/boardtape#383 (option b): CI shows,
on amd64 and arm64, that a distinguishable replacement library is the one
loaded and that the sidecar starts and answers.

The replacement is GNU FriBidi's ``libfribidi.so.0`` (LGPL-2.1-or-later), taken
from the image and changed in one place: the version text it reports. It is
otherwise the same library, so it is compatible, and both its bytes and what it
says when loaded tell it apart. Building one from FriBidi's source would need
the network, and the tests have none.

The test makes a copy of the app's folder, adds the file and the README's line
to the copy's Dockerfile, and builds it from the bases the image was built
from. In the started app it checks that:

- the file in canvas's ``build/Release`` is the replacement;
- the dynamic loader, starting from canvas's own Pango as canvas.node does,
  loads it, and it reports the changed version text;
- on amd64, the running sidecar has that very file mapped; on arm64, where
  canvas cannot be loaded (libexpat.so.1 is missing, as in the sidecar's own
  image), that this is still the only reason, so the test notices if it
  changes;
- the sidecar answers on 127.0.0.1:4416.

No PO token is minted: that needs the network, and is a manual release check.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from conftest import IMAGE, App, docker

REPO = Path(__file__).resolve().parent.parent
RELEASE = "/opt/bgutil-ytdlp-pot-provider/app/node_modules/canvas/build/Release"
# The line licenses/README.md tells the reader to add at the end of the Dockerfile.
REPLACEMENT_LINE = (
    "COPY --chown=0:0 --chmod=0644 canvas-replacements/ "
    "/opt/bgutil-ytdlp-pot-provider/app/node_modules/canvas/build/Release/"
)
LIBRARY = "libfribidi.so.0"
ORIGINAL = b"(GNU FriBidi) 1.0.10"
MARKER = b"(Boardtape-replaced)"
SIDECAR = "^(/run/rosetta/rosetta /usr/local/bin/deno )?deno run"

# Loads canvas's Pango from build/Release, as canvas.node does, then asks the
# loader for the FriBidi it brought in, by its soname, and prints its version.
LOADED_VERSION = f"""
import ctypes
ctypes.CDLL("{RELEASE}/libpango-1.0.so.0", mode=ctypes.RTLD_GLOBAL)
fribidi = ctypes.CDLL("{LIBRARY}")
print(ctypes.c_char_p.in_dll(fribidi, "fribidi_version_info").value.decode().splitlines()[0])
"""


def replace_version(library: bytes) -> bytes:
    assert len(ORIGINAL) == len(MARKER)
    assert library.count(ORIGINAL) == 1, "the bundled FriBidi's version text has changed"
    return library.replace(ORIGINAL, MARKER)


@pytest.fixture(scope="module")
def replaced(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[str, str]]:
    """The app built with a replaced FriBidi, as the README says.

    Its image's tag, and the replacement's SHA-256.
    """
    if not IMAGE:
        pytest.skip("BOARDTAPE_APP_IMAGE names no image")
    work = tmp_path_factory.mktemp("replacement")
    created = docker("create", IMAGE).stdout.strip()
    try:
        docker("cp", f"{created}:{RELEASE}/{LIBRARY}", str(work / LIBRARY))
    finally:
        docker("rm", "-f", created, check=False)
    library = replace_version((work / LIBRARY).read_bytes())

    context = work / "app"
    shutil.copytree(REPO / "boardtape", context)
    (context / "canvas-replacements").mkdir()
    (context / "canvas-replacements" / LIBRARY).write_bytes(library)
    with (context / "Dockerfile").open("a", encoding="utf-8") as dockerfile:
        dockerfile.write("\n" + REPLACEMENT_LINE + "\n")
    tag = f"boardtape-app-replacement:{uuid.uuid4().hex[:10]}"
    build = subprocess.run(
        ["docker", "build", "-t", tag, str(context)],
        capture_output=True,
        text=True,
        timeout=1200,
        check=False,
    )
    assert build.returncode == 0, build.stdout[-4000:] + build.stderr[-4000:]
    try:
        yield tag, hashlib.sha256(library).hexdigest()
    finally:
        docker("rmi", "-f", tag, check=False)


@pytest.fixture(scope="module")
def running(replaced: tuple[str, str]) -> Iterator[App]:
    app = App(image=replaced[0])
    try:
        app.start()
        app.wait_healthy()
        yield app
    finally:
        app.remove()


def sidecar_maps(app: App) -> list[str]:
    """The lines of the sidecar's /proc/PID/maps, read as the sidecar's own user."""
    script = (
        "for p in /proc/[0-9]*; do "
        f'  if tr "\\0" " " < $p/cmdline 2>/dev/null | grep -qE -- "{SIDECAR}" '
        '     && [ "$(stat -c %u $p)" = 1993 ]; then cat $p/maps; fi; '
        "done"
    )
    return app.exec(script, user="1993").stdout.splitlines()


def test_the_replacement_is_in_place(running: App, replaced: tuple[str, str]) -> None:
    found = running.exec(f"sha256sum {RELEASE}/{LIBRARY}").stdout.split()[0]
    assert found == replaced[1]
    records = json.loads(
        (REPO / "boardtape/licenses/canvas-libraries/libraries.json").read_text("utf-8")
    )
    recorded = {entry["sha256"] for arch in records["files"].values() for entry in arch.values()}
    assert found not in recorded, "the replacement must differ from every bundled file"


def test_the_loader_loads_the_replacement(running: App) -> None:
    loaded = docker(
        "exec", "-u", "1993", running.name, "python", "-I", "-c", LOADED_VERSION
    ).stdout.strip()
    assert loaded == MARKER.decode()


def test_the_running_sidecar_has_the_replacement_or_no_canvas(running: App) -> None:
    machine = running.exec("uname -m").stdout.strip()
    unresolved = {
        line.split("=>")[0].strip()
        for line in running.exec(f"ldd {RELEASE}/canvas.node").stdout.splitlines()
        if "not found" in line
    }
    mapped = [line for line in sidecar_maps(running) if f"{RELEASE}/" in line]
    if machine == "x86_64":
        assert unresolved == set()
        inode = running.exec(f"stat -c %i {RELEASE}/{LIBRARY}").stdout.strip()
        fribidi = [line.split() for line in mapped if line.endswith(f"/{LIBRARY}")]
        assert fribidi, "the sidecar has not loaded canvas's FriBidi"
        assert {fields[4] for fields in fribidi} == {inode}
    else:
        assert machine == "aarch64"
        # licenses/README.md: canvas cannot be loaded on arm64, in the sidecar's
        # own image or the app's. If that changes, check the replacement in the
        # sidecar's maps here too.
        assert unresolved == {"libexpat.so.1"}
        assert mapped == []


def test_the_sidecar_answers(running: App) -> None:
    probe = (
        "import json, urllib.request as u; "
        "print(json.load(u.urlopen('http://127.0.0.1:4416/ping', timeout=3))['version'])"
    )
    version = docker("exec", running.name, "python", "-I", "-c", probe).stdout.strip()
    tag = (
        (REPO / "boardtape" / "Dockerfile")
        .read_text("utf-8")
        .split("bgutil-ytdlp-pot-provider:")[1]
    )
    assert tag.startswith(version + "-deno@")
