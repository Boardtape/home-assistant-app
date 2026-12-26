# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The options launcher, the pin check and the licence check, without Docker."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import canvas_inventory
import check_docs
import check_licences
import check_pins
import options
import test_canvas_replacement

ROOT = Path(__file__).resolve().parent.parent
DIGEST = "sha256:" + "a" * 64
OTHER = "sha256:" + "b" * 64


# --- options.py ---------------------------------------------------------------


def test_no_options_set_nothing() -> None:
    assert options.settings({}) == {}
    assert options.settings({"own_port": False, "allowed_hosts": []}) == {}


def test_the_own_port_is_set_only_when_on() -> None:
    assert options.settings({"own_port": True}) == {"BOARDTAPE__HOME_ASSISTANT__PORT": "8001"}
    assert options.settings({"own_port": "true"}) == {}


def test_host_names_become_a_json_list() -> None:
    env = options.settings({"allowed_hosts": ["homeassistant.local", "nas.example"]})
    assert json.loads(env["BOARDTAPE__SERVER__ALLOWED_HOSTS"]) == [
        "homeassistant.local",
        "nas.example",
    ]


# What Boardtape/boardtape#515 found typed into "Host names for the own port".
MISTYPED = ["homeassistant.local:8099", "http://homeassistant.local", "*.local"]


def plain(name: str) -> str:
    """A stand-in for the server's rule for a host name, which the image holds."""
    if not name or set(name) & set(":/* "):
        raise ValueError("must be a host name or IP address")
    return name


def test_host_names_the_server_would_refuse_are_left_out_and_said() -> None:
    kept, said = options.host_names(
        {"allowed_hosts": [MISTYPED[0], "nas.example", *MISTYPED[1:]]}, plain
    )
    assert kept == ["nas.example"]
    assert len(said) == 3
    for entry, line in zip(MISTYPED, said, strict=True):
        assert line.startswith(
            f"[boardtape-app] Host names for the own port: {entry!r} is left out"
        )
        assert "no port" in line and "http://" in line
        assert "server.allowed_hosts" not in line


def test_host_names_are_all_passed_on_where_the_servers_rule_is_not_at_hand() -> None:
    assert options.host_names({"allowed_hosts": ["nas.example", *MISTYPED]}, None) == (
        ["nas.example", *MISTYPED],
        [],
    )
    assert options.host_names({}, plain) == ([], [])


def test_an_entry_with_a_password_in_it_is_not_repeated() -> None:
    kept, said = options.host_names(
        {"allowed_hosts": ["http://someone:synthetic-word@nas.example"]}, plain
    )
    assert kept == []
    assert "synthetic-word" not in said[0] and "someone" not in said[0]
    assert "is left out" in said[0]


def schema_of_a_host_name() -> str:
    """The schema of one allowed_hosts entry in config.yaml."""
    config = (ROOT / "boardtape" / "config.yaml").read_text("utf-8")
    found = re.search(
        r"^schema:\n(?:  .*\n)*?  allowed_hosts:\n    - '(.+)'\n", config, re.MULTILINE
    )
    assert found, "config.yaml: no schema for an allowed_hosts entry in single quotes"
    return found[1].replace("''", "'")


def saves(value: str) -> bool:
    """Whether the Supervisor accepts ``value`` for an allowed_hosts entry.

    As supervisor/apps/options.py reads a ``match(...)`` element: the pattern
    is what stands between the brackets, and voluptuous's Match applies it with
    ``re.match``, which anchors the start only.
    """
    element = re.fullmatch(r"match\((?P<match>.*)\)", schema_of_a_host_name())
    assert element, "the schema of an allowed_hosts entry is not a match(...)"
    return re.match(element["match"], value) is not None


def test_home_assistant_refuses_a_mistyped_host_name_when_it_is_saved() -> None:
    for entry in [
        *MISTYPED,
        "",
        "homeassistant.local/boardtape/",
        "two names",
        "a.example,b.example",
        "192.168.1.20:8099",
        "[::1]:8099",
    ]:
        assert not saves(entry), entry


def test_home_assistant_saves_what_the_server_accepts() -> None:
    for entry in [
        "homeassistant.local",
        "nas.example",
        "NAS",
        "my_host",
        "192.168.1.20",
        "b\u00fccher.example",
        "::1",
        "[fe80::1]",
        "2001:db8::1",
    ]:
        assert saves(entry), entry


def test_the_description_says_what_a_host_name_is() -> None:
    text = " ".join((ROOT / "boardtape" / "translations" / "en.yaml").read_text("utf-8").split())
    assert "no port" in text and "no http://" in text


# --- the pages Home Assistant shows (Boardtape/boardtape#517) --------------------


def words(*path: str) -> str:
    """A page's text on one line, so that a phrase is found across a line break."""
    return " ".join(ROOT.joinpath(*path).read_text("utf-8").split())


def test_the_own_ports_steps_name_the_switch_that_shows_the_port() -> None:
    # Home Assistant hides a port that is not mapped until this switch is on.
    assert "**Show disabled ports**" in words("boardtape", "DOCS.md")
    assert "Show disabled ports" in words("boardtape", "translations", "en.yaml")


def test_the_page_says_that_a_backup_holds_the_apps_image() -> None:
    page = words("boardtape", "DOCS.md")
    backups = page[page.index("## Backups") : page.index("## Updates")]
    assert "the app's image" in backups and "180 MB" in backups


def test_the_pages_offer_home_assistant_os_only() -> None:
    for path in (("README.md",), ("boardtape", "README.md"), ("boardtape", "DOCS.md")):
        assert "supervised" not in words(*path).lower(), path
    assert "on Home Assistant OS." in words("boardtape", "DOCS.md")


def test_missing_options_file_reads_as_none(tmp_path: Path) -> None:
    assert options.read_options(tmp_path / "options.json") == {}


def test_options_that_are_not_an_object_are_refused(tmp_path: Path) -> None:
    path = tmp_path / "options.json"
    path.write_text("[]")
    try:
        options.read_options(path)
    except ValueError as exc:
        assert "does not hold an object" in str(exc)
    else:
        raise AssertionError("a list was accepted")


# --- check_pins.py ------------------------------------------------------------


def app(
    tmp_path: Path, version: str = "1.2.3", image: str = "1.2.3", bgutil: str = "2.0.2-deno"
) -> Path:
    (tmp_path / "boardtape").mkdir()
    (tmp_path / "boardtape" / "Dockerfile").write_text(
        f"ARG BOARDTAPE_IMAGE=ghcr.io/boardtape/boardtape:{image}@{DIGEST}\n"
        f"ARG BGUTIL_IMAGE=brainicism/bgutil-ytdlp-pot-provider:{bgutil}@{DIGEST}\n"
    )
    (tmp_path / "boardtape" / "config.yaml").write_text(f'name: Boardtape\nversion: "{version}"\n')
    return tmp_path


def test_the_repository_pins_agree() -> None:
    assert check_pins.check(ROOT) == []


def test_pins_that_agree(tmp_path: Path) -> None:
    env = tmp_path / "versions.env"
    env.write_text(f'BGUTIL_IMAGE_TAG="2.0.2-deno@{DIGEST}"\n')
    assert check_pins.check(app(tmp_path), env) == []


def test_the_version_must_be_the_images(tmp_path: Path) -> None:
    (problem,) = check_pins.check(app(tmp_path, version="1.2.4"))
    assert "1.2.4 is not BOARDTAPE_IMAGE's 1.2.3" in problem


def test_the_sidecar_must_be_the_deno_flavour(tmp_path: Path) -> None:
    (problem,) = check_pins.check(app(tmp_path, bgutil="2.0.2"))
    assert "not a -deno tag" in problem


def test_the_sidecar_must_be_boardtapes_pin(tmp_path: Path) -> None:
    env = tmp_path / "versions.env"
    env.write_text(f'BGUTIL_IMAGE_TAG="2.0.2-deno@{OTHER}"\n')
    (problem,) = check_pins.check(app(tmp_path), env)
    assert "pins 2.0.2-deno@" + OTHER in problem


# --- check_licences.py --------------------------------------------------------


def records(release: Path) -> dict:
    """libraries.json for one synthetic library bundled on both architectures."""
    library = {
        "project": "Synthetic",
        "version": "1.0",
        "built_by": "the recipe",
        "licences": ["MIT"],
        "source": [
            {
                "url": "https://example.invalid/synthetic-1.0.tar.gz",
                "sha256": "c" * 64,
                "checked": "synthetic",
            }
        ],
        "recipe": "prebuild/Linux/Dockerfile: synthetic",
        "notices": ["COPYING"],
        "common_licences": ["MIT"],
        "embedded": [],
        "unresolved": [],
    }
    canvas = dict(
        library, notices=[], common_licences=[], notices_in_place=["node_modules/canvas/LICENSE"]
    )
    files = {
        name: {
            "library": "canvas-1.0" if name == "canvas.node" else "synthetic-1.0",
            "sha256": check_licences.sha256(release / name),
            "evidence": "synthetic",
        }
        for name in ("canvas.node", "libsynthetic.so.1")
    }
    return {
        "canvas": {
            "version": "1.0",
            "evidence": "synthetic",
            "release_assets": {
                arch: {"url": f"https://example.invalid/{arch}.tar.gz", "sha256": "d" * 64}
                for arch in check_licences.ARCHES
            },
        },
        "recipe": {
            "commit": "e" * 40,
            "files": {
                "Dockerfile": {"url": "https://example.invalid/Dockerfile", "sha256": "f" * 64}
            },
            "builders": {
                arch: {"image": f"example/{arch}:1", "digest": DIGEST}
                for arch in check_licences.ARCHES
            },
        },
        "libraries": {"canvas-1.0": canvas, "synthetic-1.0": library},
        "files": {arch: json.loads(json.dumps(files)) for arch in check_licences.ARCHES},
        "common_licences": {"MIT": "synthetic"},
        "unresolved": [],
    }


def sidecar(tmp_path: Path) -> tuple[Path, Path, Path]:
    """A sidecar folder, this repository's licence folder, and the upstream licence."""
    app_dir = tmp_path / "app"
    modules = app_dir / "node_modules"
    for name, files in {
        "with-licence": ["LICENSE.md"],
        "readme-only": ["README.md"],
        "@scope/listed-here": [],
    }.items():
        folder = modules / name
        folder.mkdir(parents=True)
        (folder / "package.json").write_text(json.dumps({"name": name}))
        for file in files:
            (folder / file).write_text("synthetic")
    listed_here = modules / "@scope" / "listed-here"
    (listed_here / "package.json").write_text(
        json.dumps({"name": "@scope/listed-here", "version": "1.0"})
    )
    (listed_here / "synthetic.wasm").write_text("synthetic wasm")
    nested = modules / "with-licence" / "node_modules" / "nested"
    nested.mkdir(parents=True)
    (nested / "package.json").write_text(json.dumps({"name": "nested"}))
    (nested / "COPYING").write_text("synthetic")
    example = modules / "with-licence" / "example"
    example.mkdir()
    (example / "package.json").write_text(json.dumps({"name": "not-a-package"}))
    release = modules / "canvas" / "build" / "Release"
    release.mkdir(parents=True)
    (modules / "canvas" / "package.json").write_text(
        json.dumps({"name": "canvas", "version": "1.0"})
    )
    (modules / "canvas" / "LICENSE").write_text("synthetic")
    (release / "canvas.node").write_text("synthetic")
    (release / "libsynthetic.so.1").write_text("synthetic")

    here = tmp_path / "here"
    (here / "npm" / "@scope" / "listed-here").mkdir(parents=True)
    (here / "npm" / "@scope" / "listed-here" / "LICENSE").write_text("synthetic")
    (here / "npm" / "@scope" / "listed-here" / "embedded-1.0").mkdir()
    (here / "npm" / "@scope" / "listed-here" / "embedded-1.0" / "COPYING").write_text("synthetic")
    (here / "README.md").write_text("synthetic")
    wasm_digest = check_licences.sha256(listed_here / "synthetic.wasm")
    (here / "npm" / "packages.json").write_text(
        json.dumps(
            {
                "readme-only": {"in_place": "README.md"},
                "@scope/listed-here": {
                    "here": "@scope/listed-here",
                    "version": "1.0",
                    "files": {"synthetic.wasm": wasm_digest},
                    "embedded": [
                        {
                            "name": "synthetic-embedded",
                            "release": "1.0",
                            "licence": "MIT",
                            "in": ["synthetic.wasm"],
                            "notices": ["embedded-1.0/COPYING"],
                        }
                    ],
                },
            }
        )
    )
    libraries = here / "canvas-libraries"
    (libraries / "synthetic-1.0").mkdir(parents=True)
    (libraries / "synthetic-1.0" / "COPYING").write_text("synthetic")
    (libraries / "common-licenses").mkdir()
    (libraries / "common-licenses" / "MIT").write_text("synthetic")
    write_records(here, records(release))
    upstream = tmp_path / "LICENSE"
    upstream.write_text("synthetic")
    return app_dir, here, upstream


def write_records(here: Path, data: dict) -> None:
    (here / "canvas-libraries" / "libraries.json").write_text(json.dumps(data))


def read_records(here: Path) -> dict:
    return json.loads((here / "canvas-libraries" / "libraries.json").read_text())


def test_everything_has_its_licence(tmp_path: Path) -> None:
    for arch in check_licences.ARCHES:
        assert check_licences.check(*sidecar(tmp_path / arch), arch=arch) == []


def test_a_package_with_no_licence_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    folder = app_dir / "node_modules" / "with-licence" / "node_modules" / "unlicensed"
    folder.mkdir()
    (folder / "package.json").write_text(json.dumps({"name": "unlicensed"}))
    assert check_licences.check(app_dir, here, upstream, arch="amd64") == [
        "npm package unlicensed has no licence file, in place or in npm/"
    ]


def test_a_listed_package_that_is_gone_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    shutil.rmtree(app_dir / "node_modules" / "readme-only")
    assert check_licences.check(app_dir, here, upstream, arch="amd64") == [
        "npm/packages.json lists readme-only, which is not in the image"
    ]


def _listed(here: Path) -> dict:
    return json.loads((here / "npm" / "packages.json").read_text())


def _write_listed(here: Path, data: dict) -> None:
    (here / "npm" / "packages.json").write_text(json.dumps(data))


def test_another_release_of_a_package_with_embedded_code_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    package = app_dir / "node_modules" / "@scope" / "listed-here" / "package.json"
    package.write_text(json.dumps({"name": "@scope/listed-here", "version": "2.0"}))
    assert check_licences.check(app_dir, here, upstream, arch="amd64") == [
        "npm package @scope/listed-here is 2.0, not 1.0 as recorded: "
        "record what its files embed again"
    ]


def test_a_changed_or_missing_file_with_embedded_code_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    wasm = app_dir / "node_modules" / "@scope" / "listed-here" / "synthetic.wasm"
    wasm.write_text("another build")
    assert check_licences.check(app_dir, here, upstream, arch="amd64") == [
        "npm package @scope/listed-here: synthetic.wasm is not the file recorded"
    ]
    wasm.unlink()
    assert check_licences.check(app_dir, here, upstream, arch="amd64") == [
        "npm package @scope/listed-here: recorded file synthetic.wasm is missing"
    ]


def test_an_embedded_record_needs_its_notices_and_files(tmp_path: Path) -> None:
    _, here, _ = sidecar(tmp_path)
    (here / "npm" / "@scope" / "listed-here" / "embedded-1.0" / "COPYING").unlink()
    assert check_licences.check_embedded(here) == [
        "npm/packages.json: @scope/listed-here: embedded synthetic-embedded: "
        "npm/@scope/listed-here/embedded-1.0/COPYING is missing or empty"
    ]
    data = _listed(here)
    entry = data["@scope/listed-here"]
    del entry["version"]
    entry["embedded"].append({"name": "unnamed", "in": ["other.wasm"], "notices": []})
    entry["embedded"][0]["in"] = ["other.wasm"]
    _write_listed(here, data)
    assert check_licences.check_embedded(here) == [
        "npm/packages.json: @scope/listed-here records embedded code but no version",
        "npm/packages.json: @scope/listed-here: embedded synthetic-embedded "
        "must name the recorded files it is in",
        "npm/packages.json: @scope/listed-here: embedded synthetic-embedded: "
        "npm/@scope/listed-here/embedded-1.0/COPYING is missing or empty",
        "npm/packages.json: @scope/listed-here: "
        "an embedded record needs a name, a release and a licence",
    ]


def test_a_new_canvas_library_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    (app_dir / "node_modules" / "canvas" / "build" / "Release" / "libnew.so.2").write_text("x")
    (problem,) = check_licences.check(app_dir, here, upstream, arch="arm64")
    assert (
        problem
        == "canvas bundles libnew.so.2 on arm64, which canvas-libraries/libraries.json lacks"
    )


def test_a_changed_canvas_library_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    (app_dir / "node_modules" / "canvas" / "build" / "Release" / "libsynthetic.so.1").write_text(
        "y"
    )
    (problem,) = check_licences.check(app_dir, here, upstream, arch="amd64")
    assert "libsynthetic.so.1 on amd64 is not the file libraries.json records" in problem


def test_a_recorded_library_that_is_gone_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    (app_dir / "node_modules" / "canvas" / "build" / "Release" / "libsynthetic.so.1").unlink()
    (problem,) = check_licences.check(app_dir, here, upstream, arch="amd64")
    assert problem == "libraries.json records libsynthetic.so.1 on amd64, which the image lacks"


def test_another_canvas_release_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    (app_dir / "node_modules" / "canvas" / "package.json").write_text(
        json.dumps({"name": "canvas", "version": "1.1"})
    )
    (problem,) = check_licences.check(app_dir, here, upstream, arch="amd64")
    assert problem == "canvas is 1.1 in the image, but libraries.json records 1.0"


def test_records_are_checked_for_the_other_architecture_too(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    data = read_records(here)
    data["files"]["arm64"]["libsynthetic.so.1"]["evidence"] = ""
    del data["recipe"]["builders"]["arm64"]["digest"]
    write_records(here, data)
    assert check_licences.check(app_dir, here, upstream, arch="amd64") == [
        "libraries.json: the arm64 builder image needs its image and digest",
        "libraries.json: arm64 libsynthetic.so.1 gives no evidence for its release",
    ]


def test_a_library_record_needs_its_grants_source_and_notices(tmp_path: Path) -> None:
    _, here, _ = sidecar(tmp_path)
    data = read_records(here)
    library = data["libraries"]["synthetic-1.0"]
    library["licences"] = []
    library["source"][0]["sha256"] = "not a checksum"
    library["notices"].append("NOTICE")
    del library["unresolved"]
    write_records(here, data)
    where = "libraries.json: library synthetic-1.0"
    assert check_licences.check_records(here) == [
        f"{where} names no licence grants",
        f"{where}: a source needs a url, a sha256 and how it was checked",
        f"{where}: unresolved must be a list of text (it may be empty)",
        f"{where}: canvas-libraries/synthetic-1.0/NOTICE is missing or empty",
    ]


def test_unrecorded_folders_and_unused_libraries_fail(tmp_path: Path) -> None:
    _, here, _ = sidecar(tmp_path)
    (here / "canvas-libraries" / "stale-0.9").mkdir()
    data = read_records(here)
    data["libraries"]["unused-2.0"] = data["libraries"]["synthetic-1.0"]
    write_records(here, data)
    (here / "canvas-libraries" / "unused-2.0").mkdir()
    (here / "canvas-libraries" / "unused-2.0" / "COPYING").write_text("synthetic")
    assert check_licences.check_records(here) == [
        "libraries.json: library unused-2.0 is recorded but no file is",
        "canvas-libraries/stale-0.9 is not a recorded library's folder",
    ]


def test_a_notice_with_a_manifests_name_fails(tmp_path: Path) -> None:
    _, here, _ = sidecar(tmp_path)
    (here / "canvas-libraries" / "synthetic-1.0" / "Cargo.lock").write_text("synthetic")
    (here / "npm" / "@scope" / "listed-here" / "package-lock.json").write_text("{}")
    assert check_licences.check_records(here) == [
        "canvas-libraries/synthetic-1.0/Cargo.lock has a manifest's name, which GitHub's "
        "dependency graph reads as a project: keep it as Cargo.lock.txt",
        "npm/@scope/listed-here/package-lock.json has a manifest's name, which GitHub's "
        "dependency graph reads as a project: keep it as package-lock.json.txt",
    ]


def test_the_repositorys_notices_have_no_manifests_name() -> None:
    assert check_licences.check_manifest_names(ROOT / "boardtape" / "licenses") == []


def test_a_lock_file_notice_is_written_under_its_kept_name(tmp_path: Path) -> None:
    work, out = tmp_path / "work", tmp_path / "out"
    release = work / "sources" / "synthetic-1.0" / "tree" / "synthetic-1.0"
    release.mkdir(parents=True)
    (release / "COPYING").write_text("synthetic licence")
    (release / "Cargo.lock").write_text("synthetic lock")
    out.mkdir()
    (out / "libraries.json").write_text(
        json.dumps(
            {
                "libraries": {"synthetic-1.0": {"notices": ["COPYING", "Cargo.lock.txt"]}},
                "common_licences": {},
            }
        )
    )
    canvas_inventory.notices(work, out)
    folder = out / "synthetic-1.0"
    assert sorted(p.name for p in folder.iterdir()) == ["COPYING", "Cargo.lock.txt"]
    assert (folder / "Cargo.lock.txt").read_text() == "synthetic lock"


def test_a_notice_in_place_must_be_in_the_image(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    data = read_records(here)
    data["libraries"]["canvas-1.0"]["notices_in_place"] = ["node_modules/canvas/Readme.md"]
    write_records(here, data)
    (problem,) = check_licences.check(app_dir, here, upstream, arch="amd64")
    assert (
        problem
        == "library canvas-1.0: its notice node_modules/canvas/Readme.md is not in the image"
    )


def test_a_missing_upstream_licence_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    upstream.unlink()
    (problem,) = check_licences.check(app_dir, here, upstream, arch="amd64")
    assert "the sidecar's licence is missing" in problem


def test_the_repositorys_canvas_records_are_complete() -> None:
    assert check_licences.check_records(ROOT / "boardtape" / "licenses") == []


def test_the_repositorys_embedded_code_records_are_complete() -> None:
    assert check_licences.check_embedded(ROOT / "boardtape" / "licenses") == []


def test_the_licence_readme_gives_the_replacement_line() -> None:
    readme = (ROOT / "boardtape" / "licenses" / "README.md").read_text("utf-8")
    assert test_canvas_replacement.REPLACEMENT_LINE in readme


# --- canvas_inventory.py -------------------------------------------------------


def test_no_workflow_runs_the_canvas_inventory() -> None:
    """It downloads source archives, so only a person runs it, by hand."""
    for workflow in (ROOT / ".github").rglob("*"):
        if workflow.is_file():
            assert "canvas_inventory" not in workflow.read_text("utf-8"), workflow
    assert "canvas_inventory" not in (ROOT / "boardtape" / "Dockerfile").read_text("utf-8")


def test_a_dry_run_downloads_and_runs_nothing(tmp_path: Path, monkeypatch, capsys) -> None:
    def refuse(*args, **kwargs):
        raise AssertionError("a dry run reached the network or Docker")

    monkeypatch.setattr(canvas_inventory.urllib.request, "urlopen", refuse)
    monkeypatch.setattr(canvas_inventory.subprocess, "run", refuse)
    work = tmp_path / "work"
    assert canvas_inventory.main(["fetch", "--work", str(work), "--dry-run"]) == 0
    assert not work.exists()
    said = capsys.readouterr().out
    assert "would download https://cairographics.org/releases/cairo-1.16.0.tar.xz" in said
    assert "would run docker create --platform linux/arm64" in said


def test_offline_with_nothing_downloaded_fails(tmp_path: Path, capsys) -> None:
    assert canvas_inventory.main(["fetch", "--work", str(tmp_path), "--offline"]) == 1
    assert "--offline downloads nothing" in capsys.readouterr().err


def test_the_work_folder_must_be_outside_the_repository(capsys) -> None:
    assert canvas_inventory.main(["fetch", "--work", str(ROOT / "work"), "--dry-run"]) == 1
    assert "outside the repository" in capsys.readouterr().err


def test_debians_copyright_is_taken_from_its_diff() -> None:
    diff = (
        b"--- p-1.orig/debian/control\n+++ p-1/debian/control\n@@ -0,0 +1,1 @@\n+Source: p\n"
        b"--- p-1.orig/debian/copyright\n+++ p-1/debian/copyright\n@@ -0,0 +1,3 @@\n"
        b"+Copyright 2026 Someone\n+\n+ licence text\n"
    )
    assert canvas_inventory.debian_copyright_from_diff(diff) == (
        b"Copyright 2026 Someone\n\n licence text\n"
    )


# --- check_docs.py ------------------------------------------------------------


def test_the_apps_pages_pass() -> None:
    assert check_docs.check() == []


def test_an_image_fails(tmp_path: Path) -> None:
    (tmp_path / "DOCS.md").write_text("# Title\n\n![Hero](https://example.invalid/hero.png)\n")
    assert check_docs.check(tmp_path) == ["DOCS.md:3: an image; these pages carry none"]


def test_an_html_image_fails(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text('<img src="docs/assets/hero.png" alt="">\n')
    (problem,) = check_docs.check(tmp_path)
    assert "an image" in problem


def test_a_relative_link_fails(tmp_path: Path) -> None:
    (tmp_path / "DOCS.md").write_text("See [the licences](licenses/README.md).\n")
    assert check_docs.check(tmp_path) == [
        "DOCS.md:1: licenses/README.md is not an absolute https address"
    ]
