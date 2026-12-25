# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Turn the app's options into Boardtape's settings, then run the command.

The entrypoint runs this as the server's user, after it has dropped root, with
the command to run as its arguments (``boardtape serve``). The Supervisor
writes the options the user chose on the app's Configuration tab to
``/data/options.json``, checked against ``config.yaml``'s schema.

- ``own_port``: HA-10's own port (ADR-0023 decision 26), off by default. On,
  the server also listens on container port 8001, which the app's Network
  settings map to a host port of the user's choice. Off, the setting is not
  set, so the server does not listen there at all, whatever the mapping.
- ``allowed_hosts``: ``server.allowed_hosts``, empty by default. IP addresses
  always pass the host check on the own port; any other name must be listed.
  The schema refuses the common mistakes when the options are saved: a port, a
  scheme, a path, a wildcard. The server's rule is stricter than a pattern can
  say, and the server stops on a name it refuses, so an entry the server would
  refuse is left out here, and the log says which and why
  (Boardtape/boardtape#515). The app then starts, and only that name is
  refused on the own port. Leaving a name out never widens the host check.

Every other setting the app needs is in the image's environment. Any other
setting the server refuses stops it with the server's own message.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable
from pathlib import Path

OPTIONS = Path("/data/options.json")
OWN_PORT = 8001

#: The server's rule for one host name: the name as it keeps it, or ValueError.
HostRule = Callable[[str], str]


def servers_host_rule() -> HostRule | None:
    """The rule the server in this image applies to ``server.allowed_hosts``.

    None where it cannot be had, as outside the image: every name is then
    passed on, and the server decides, as it did before this check.
    tests/test_entrypoint.py fails when the image no longer has it.
    """
    try:
        from boardtape.config.settings import host_header_name
    except ImportError:
        return None
    return host_header_name


def host_names(options: dict[str, object], rule: HostRule | None) -> tuple[list[str], list[str]]:
    """The host names to pass on, and a log line for each one left out."""
    hosts = options.get("allowed_hosts") or []
    if not isinstance(hosts, list):
        return [], []
    kept: list[str] = []
    said: list[str] = []
    for host in hosts:
        entry = str(host)
        try:
            if rule is not None:
                rule(entry)
        except ValueError:
            # Not the entry itself when it may hold a password, as a pasted address can.
            shown = "an entry with a user name in it" if "@" in entry else repr(entry)
            said.append(
                f"[boardtape-app] Host names for the own port: {shown} is left out, because "
                "it is not a host name alone. Write the name with no port, no http:// and no "
                "wildcard, such as homeassistant.local. Boardtape starts without it, and "
                "refuses that name on its own port until the option is corrected."
            )
        else:
            kept.append(entry)
    return kept, said


def settings(options: dict[str, object]) -> dict[str, str]:
    """The environment variables that the app's options set."""
    env: dict[str, str] = {}
    if options.get("own_port") is True:
        env["BOARDTAPE__HOME_ASSISTANT__PORT"] = str(OWN_PORT)
    hosts = options.get("allowed_hosts") or []
    if isinstance(hosts, list) and hosts:
        env["BOARDTAPE__SERVER__ALLOWED_HOSTS"] = json.dumps([str(h) for h in hosts])
    return env


def read_options(path: Path = OPTIONS) -> dict[str, object]:
    """The options, or none when the Supervisor wrote none."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    options = json.loads(text)
    if not isinstance(options, dict):
        raise ValueError(f"{path} does not hold an object")
    return options


def main(argv: list[str]) -> None:
    if not argv:
        sys.exit("[boardtape-app] no command to run")
    try:
        options = read_options()
    except (OSError, ValueError) as exc:
        sys.exit(f"[boardtape-app] could not read the app's options: {exc}. The app stops.")
    hosts, said = host_names(options, servers_host_rule() if options.get("allowed_hosts") else None)
    for line in said:
        print(line, file=sys.stderr, flush=True)
    os.environ.update(settings({**options, "allowed_hosts": hosts}))
    os.execvp(argv[0], argv)


if __name__ == "__main__":
    main(sys.argv[1:])
