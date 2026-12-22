# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The options launcher, the pin check and the licence check, without Docker."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import check_docs
import check_licences
import check_pins
import options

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
    nested = modules / "with-licence" / "node_modules" / "nested"
    nested.mkdir(parents=True)
    (nested / "package.json").write_text(json.dumps({"name": "nested"}))
    (nested / "COPYING").write_text("synthetic")
    example = modules / "with-licence" / "example"
    example.mkdir()
    (example / "package.json").write_text(json.dumps({"name": "not-a-package"}))
    release = modules / "canvas" / "build" / "Release"
    release.mkdir(parents=True)
    (modules / "canvas" / "package.json").write_text(json.dumps({"name": "canvas"}))
    (modules / "canvas" / "LICENSE").write_text("synthetic")
    (release / "canvas.node").write_text("synthetic")
    (release / "libsynthetic.so.1").write_text("synthetic")

    here = tmp_path / "here"
    (here / "npm" / "@scope" / "listed-here").mkdir(parents=True)
    (here / "npm" / "@scope" / "listed-here" / "LICENSE").write_text("synthetic")
    (here / "README.md").write_text("synthetic")
    (here / "npm" / "packages.json").write_text(
        json.dumps(
            {
                "readme-only": {"in_place": "README.md"},
                "@scope/listed-here": {"here": "@scope/listed-here"},
            }
        )
    )
    (here / "canvas-libraries" / "libsynthetic1").mkdir(parents=True)
    (here / "canvas-libraries" / "libsynthetic1" / "copyright").write_text("synthetic")
    (here / "canvas-libraries" / "libraries.json").write_text(
        json.dumps({"canvas.node": {"here": None}, "libsynthetic.so.1": {"here": "libsynthetic1"}})
    )
    upstream = tmp_path / "LICENSE"
    upstream.write_text("synthetic")
    return app_dir, here, upstream


def test_everything_has_its_licence(tmp_path: Path) -> None:
    assert check_licences.check(*sidecar(tmp_path)) == []


def test_a_package_with_no_licence_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    folder = app_dir / "node_modules" / "with-licence" / "node_modules" / "unlicensed"
    folder.mkdir()
    (folder / "package.json").write_text(json.dumps({"name": "unlicensed"}))
    assert check_licences.check(app_dir, here, upstream) == [
        "npm package unlicensed has no licence file, in place or in npm/"
    ]


def test_a_listed_package_that_is_gone_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    shutil.rmtree(app_dir / "node_modules" / "readme-only")
    assert check_licences.check(app_dir, here, upstream) == [
        "npm/packages.json lists readme-only, which is not in the image"
    ]


def test_a_new_canvas_library_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    (app_dir / "node_modules" / "canvas" / "build" / "Release" / "libnew.so.2").write_text("x")
    (problem,) = check_licences.check(app_dir, here, upstream)
    assert "libnew.so.2" in problem


def test_a_missing_upstream_licence_fails(tmp_path: Path) -> None:
    app_dir, here, upstream = sidecar(tmp_path)
    upstream.unlink()
    (problem,) = check_licences.check(app_dir, here, upstream)
    assert "the sidecar's licence is missing" in problem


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
