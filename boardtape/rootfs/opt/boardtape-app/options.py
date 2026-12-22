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

Every other setting the app needs is in the image's environment. A setting the
server refuses stops it with the server's own message.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

OPTIONS = Path("/data/options.json")
OWN_PORT = 8001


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
    os.environ.update(settings(options))
    os.execvp(argv[0], argv)


if __name__ == "__main__":
    main(sys.argv[1:])
