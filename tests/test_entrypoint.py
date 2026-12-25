# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The entrypoint, in the built image (ADR-0030 decision 7, and decisions 2 to 10).

The image starts with /data and /media owned by root, as the Supervisor mounts
them, and with files in /data owned by root and 0644, as a restore and the
Supervisor's options.json leave them. The tests check the owners and modes
after the start, the users, capabilities and no-new-privileges of the server
and the sidecar, that neither can write where it must not, that the sidecar
listens on loopback only and is restarted, and that a stop is clean.
"""

from __future__ import annotations

import time

import pytest
from conftest import IMAGE, App, docker

# Docker's default capabilities: what the Supervisor gives every app, and what
# tini, as root, keeps.
NO_CAPS = "0000000000000000"
# The sidecar's Deno, not the shell loop that restarts it. Under Rosetta, on an
# Apple silicon Mac's amd64 emulation, the command line starts with Rosetta.
SIDECAR = "^(/run/rosetta/rosetta /usr/local/bin/deno )?deno run"
DROP = (
    "setpriv --reuid={0} --regid={0} "
    "--clear-groups --inh-caps=-all --bounding-set=-all --no-new-privs --"
)


def status(app: App, match: str) -> dict[str, str]:
    """The /proc status of the one process, not root's, whose command line matches ``match``."""
    script = (
        "for p in /proc/[0-9]*; do "
        f'  if tr "\\0" " " < $p/cmdline 2>/dev/null | grep -qE -- "{match}"; then '
        "    grep -E '^(Uid|Gid|Groups|Cap[A-Za-z]+|NoNewPrivs):' $p/status; echo ---; "
        "  fi; "
        "done"
    )
    blocks = [b for b in app.exec(script).stdout.split("---") if b.strip()]
    # The grep in the loop matches its own shell; the target is the block that is not root's shell.
    found = []
    for block in blocks:
        fields = dict(line.split(":", 1) for line in block.strip().splitlines())
        found.append({k: v.strip() for k, v in fields.items()})
    candidates = [f for f in found if f["Uid"].split()[0] != "0"]
    assert len(candidates) == 1, f"expected one process matching {match!r}, found {found}"
    return candidates[0]


def stat(app: App, path: str) -> str:
    return app.exec(f"stat -c '%u:%g %a %F' {path}").stdout.strip()


# What a restore of the app's backup leaves, as measured on the development VM:
# the same files, given back 0644 (secrets.key included), here also owned by
# root, as a root process or an older release could leave them. Plus the
# Supervisor's options.json (root, 0600), a link out of /data, and another
# app's folder in /media.
RESTORED = """
set -e
find /data -xdev ! -type l -exec chown 0:0 {} +
find /data -xdev -type d -exec chmod 0755 {} +
find /data -xdev -type f -exec chmod 0644 {} +
echo '{}' > /data/options.json && chmod 0600 /data/options.json
ln -s /etc/passwd /data/link-out
chown 0:0 /media/boardtape && chmod 0755 /media
mkdir -p /media/other-app && echo synthetic > /media/other-app/file
"""


@pytest.fixture
def running(app: App) -> App:
    """The app, started once, stopped, restored as root's 0644 files, and started again."""
    app.start()
    app.wait_healthy()
    docker("rm", "-f", app.name)
    app.prepare(RESTORED)
    app.start()
    app.wait_healthy()
    return app


def test_data_is_the_servers_and_private(running: App) -> None:
    assert stat(running, "/data") == "1000:1000 700 directory"
    listing = running.exec(
        "find /data -xdev ! -type l -printf '%U:%G %m %p\\n'"
    ).stdout.splitlines()
    assert listing, "nothing listed in /data"
    for line in listing:
        owner, mode, _ = line.split(" ", 2)
        assert owner == "1000:1000", line
        assert int(mode, 8) & 0o077 == 0, line
    assert stat(running, "/data/secrets.key") == "1000:1000 600 regular file"
    assert stat(running, "/data/boardtape.db") == "1000:1000 600 regular file"
    assert stat(running, "/data/options.json").startswith("1000:1000 600")


def test_links_in_data_are_not_followed(running: App) -> None:
    assert running.exec("stat -c %F /data/link-out").stdout.strip() == "symbolic link"
    assert stat(running, "/etc/passwd") == "0:0 644 regular file"


def test_the_library_folder_is_prepared_and_nothing_else_in_media(running: App) -> None:
    assert stat(running, "/media") == "0:0 755 directory"
    assert stat(running, "/media/boardtape") == "1000:1000 755 directory"
    assert stat(running, "/media/other-app") == "0:0 755 directory"
    assert stat(running, "/media/other-app/file") == "0:0 644 regular file"


def test_the_server_runs_as_1000_with_no_capabilities(running: App) -> None:
    server = status(running, "boardtape serve")
    assert server["Uid"].split() == ["1000"] * 4
    assert server["Gid"].split() == ["1000"] * 4
    assert server["Groups"] == ""
    for cap in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb"):
        assert server[cap] == NO_CAPS, cap
    assert server["NoNewPrivs"] == "1"


def test_the_sidecar_runs_as_its_own_user_with_no_capabilities(running: App) -> None:
    sidecar = status(running, SIDECAR)
    assert sidecar["Uid"].split() == ["1993"] * 4
    assert sidecar["Groups"] == ""
    for cap in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb"):
        assert sidecar[cap] == NO_CAPS, cap
    assert sidecar["NoNewPrivs"] == "1"


def test_the_server_can_write_its_folders_and_not_the_rest_of_media(running: App) -> None:
    as_server = DROP.format(1000)
    running.exec(f"{as_server} touch /media/boardtape/written /data/written /tmp/written")
    refused = running.exec(f"{as_server} touch /media/written", check=False)
    assert refused.returncode != 0
    refused = running.exec(f"{as_server} touch /media/other-app/written", check=False)
    assert refused.returncode != 0
    refused = running.exec(f"{as_server} touch /share/written", check=False)
    assert refused.returncode != 0


def test_the_sidecar_cannot_read_data_or_write_its_own_files(running: App) -> None:
    as_sidecar = DROP.format(1993)
    assert running.exec(f"{as_sidecar} ls /data", check=False).returncode != 0
    refused = running.exec(
        f"{as_sidecar} touch /opt/bgutil-ytdlp-pot-provider/app/src/written", check=False
    )
    assert refused.returncode != 0


def test_the_sidecar_listens_on_loopback_only(running: App) -> None:
    # /proc/net/tcp: local address in hex, state 0A is LISTEN. 4416 is 0x1140.
    listening = [
        line.split()[1]
        for line in running.exec("cat /proc/net/tcp /proc/net/tcp6").stdout.splitlines()[1:]
        if len(line.split()) > 3 and line.split()[3] == "0A" and line.split()[1].endswith(":1140")
    ]
    assert listening, "nothing listens on port 4416"
    assert set(listening) <= {"0100007F:1140", "00000000000000000000000001000000:1140"}, listening


def test_the_sidecar_is_restarted_when_it_exits(running: App) -> None:
    before = status(running, SIDECAR)
    # The image has no ps or pkill: find the sidecar's Deno in /proc.
    running.exec(
        "for p in /proc/[0-9]*; do "
        "  if tr '\\0' ' ' < $p/cmdline 2>/dev/null"
        f"    | grep -qE '{SIDECAR}'; then kill ${{p#/proc/}}; fi; "
        "done"
    )
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        time.sleep(1)
        ping = docker(
            "exec",
            running.name,
            "python",
            "-I",
            "-c",
            "import urllib.request as u; u.urlopen('http://127.0.0.1:4416/ping', timeout=3)",
            check=False,
        )
        if ping.returncode == 0 and "the PO-token sidecar stopped" in running.logs():
            break
    else:
        pytest.fail(f"the sidecar did not come back:\n{running.logs()}")
    assert status(running, SIDECAR)["Uid"] == before["Uid"]


def test_a_stop_is_clean(running: App) -> None:
    docker("stop", "-t", "20", running.name)
    code = docker("inspect", "-f", "{{.State.ExitCode}}", running.name).stdout.strip()
    assert code == "0", running.logs()


def test_the_sidecar_major_matches_the_plugins() -> None:
    if not IMAGE:
        pytest.skip("BOARDTAPE_APP_IMAGE names no image")
    read = (
        "import json; "
        "b = json.load(open('/opt/boardtape/bundled-versions.json')); "
        "s = json.load(open('/opt/bgutil-ytdlp-pot-provider/app/package.json')); "
        "print(b['bgutil-ytdlp-pot-provider'], s['version'])"
    )
    result = docker(
        "run", "--rm", "--network", "none", "--entrypoint", "python", IMAGE, "-I", "-c", read
    )
    plugin, sidecar = result.stdout.split()
    assert plugin.split(".")[0] == sidecar.split(".")[0], (plugin, sidecar)


def test_a_library_folder_that_is_a_link_stops_the_app(app: App) -> None:
    app.prepare("ln -s /tmp /media/boardtape")
    result = app.run("true")
    assert result.returncode != 0
    assert "/media/boardtape is not a folder. The app stops." in result.stderr


def test_the_options_set_the_own_port_and_host_names(app: App) -> None:
    app.options({"own_port": True, "allowed_hosts": ["homeassistant.local"]})
    env = app.run("env")
    assert env.returncode == 0, env.stderr
    assert "BOARDTAPE__HOME_ASSISTANT__PORT=8001" in env.stdout.splitlines()
    assert 'BOARDTAPE__SERVER__ALLOWED_HOSTS=["homeassistant.local"]' in env.stdout.splitlines()
    assert "BOARDTAPE__HOME_ASSISTANT__ENABLED=true" in env.stdout.splitlines()
    assert 'BOARDTAPE__IMPORTS__ROOTS=["/share"]' in env.stdout.splitlines()


# Boardtape/boardtape#515: what was typed into "Host names for the own port".
MISTYPED = ["homeassistant.local:8099", "http://homeassistant.local", "*.local"]


def test_a_mistyped_host_name_is_left_out_and_said(app: App) -> None:
    app.options({"own_port": True, "allowed_hosts": [MISTYPED[0], "nas.example", *MISTYPED[1:]]})
    env = app.run("env")
    assert env.returncode == 0, env.stderr
    assert 'BOARDTAPE__SERVER__ALLOWED_HOSTS=["nas.example"]' in env.stdout.splitlines()
    for entry in MISTYPED:
        assert f"[boardtape-app] Host names for the own port: {entry!r} is left out" in env.stderr


def test_a_mistyped_host_name_does_not_stop_the_app(app: App) -> None:
    app.options({"own_port": True, "allowed_hosts": [*MISTYPED, "nas.example"]})
    app.start()
    app.wait_healthy()
    assert "Host names for the own port: 'homeassistant.local:8099' is left out" in app.logs()


def test_by_default_the_own_port_is_off(app: App) -> None:
    app.options({"own_port": False, "allowed_hosts": []})
    env = app.run("env")
    assert env.returncode == 0, env.stderr
    assert not [
        line
        for line in env.stdout.splitlines()
        if line.startswith("BOARDTAPE__HOME_ASSISTANT__PORT=")
    ]
    assert not [
        line
        for line in env.stdout.splitlines()
        if line.startswith("BOARDTAPE__SERVER__ALLOWED_HOSTS=")
    ]
