# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Helpers for the tests that run the app's image.

They need Docker and an image built from ``boardtape/``, named by the
environment variable ``BOARDTAPE_APP_IMAGE``; without it they are skipped.
Every container runs with ``--network none``. The folders the Supervisor would
mount are Docker volumes, prepared as root before the app starts, as the
Supervisor leaves them (``root:root 0755``).
"""

from __future__ import annotations

import json
import os
import subprocess
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field

import pytest

IMAGE = os.environ.get("BOARDTAPE_APP_IMAGE", "")


def docker(
    *args: str, check: bool = True, timeout: float = 120
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, check=check, timeout=timeout
    )


@dataclass
class App:
    """One app container, with its /data and /media volumes."""

    name: str = field(default_factory=lambda: f"bt-app-test-{uuid.uuid4().hex[:10]}")
    started: bool = False
    image: str = IMAGE

    @property
    def data(self) -> str:
        return f"{self.name}-data"

    @property
    def media(self) -> str:
        return f"{self.name}-media"

    def mounts(self) -> list[str]:
        return [
            "-v",
            f"{self.data}:/data",
            "-v",
            f"{self.media}:/media",
            "-v",
            f"{self.name}-share:/share:ro",
        ]

    def prepare(self, script: str) -> None:
        """Run a shell script as root against the volumes, before the app starts."""
        docker(
            "run",
            "--rm",
            "--network",
            "none",
            "--user",
            "0",
            "--entrypoint",
            "sh",
            *self.mounts(),
            self.image,
            "-c",
            script,
        )

    def options(self, options: dict[str, object]) -> None:
        """Write options.json as the Supervisor does: root's, 0600."""
        text = json.dumps(options).replace("'", "'\\''")
        self.prepare(f"printf '%s' '{text}' > /data/options.json && chmod 0600 /data/options.json")

    def run(self, *command: str) -> subprocess.CompletedProcess[str]:
        """Run the app's entrypoint with another command, to its end."""
        return docker(
            "run",
            "--rm",
            "--network",
            "none",
            "--name",
            self.name,
            *self.mounts(),
            self.image,
            *command,
            check=False,
        )

    def start(self) -> None:
        docker("run", "-d", "--network", "none", "--name", self.name, *self.mounts(), self.image)
        self.started = True

    def exec(
        self, script: str, check: bool = True, user: str = "0"
    ) -> subprocess.CompletedProcess[str]:
        """Run a shell script in the running app, as root unless ``user`` is given."""
        return docker("exec", "-u", user, self.name, "sh", "-c", script, check=check)

    def wait_healthy(self, timeout: float = 90) -> None:
        probe = (
            "import urllib.request as u; "
            "u.urlopen('http://127.0.0.1:8000/api/v1/system/health', timeout=3).read(); "
            "u.urlopen('http://127.0.0.1:4416/ping', timeout=3).read()"
        )
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if docker("exec", self.name, "python", "-I", "-c", probe, check=False).returncode == 0:
                return
            if docker("inspect", "-f", "{{.State.Running}}", self.name).stdout.strip() != "true":
                break
            time.sleep(1)
        logs = docker("logs", self.name, check=False)
        pytest.fail(f"the app did not become healthy:\n{logs.stdout}\n{logs.stderr}")

    def logs(self) -> str:
        result = docker("logs", self.name, check=False)
        return result.stdout + result.stderr

    def remove(self) -> None:
        docker("rm", "-f", "-v", self.name, check=False)
        docker("volume", "rm", "-f", self.data, self.media, f"{self.name}-share", check=False)


@pytest.fixture
def app() -> Iterator[App]:
    if not IMAGE:
        pytest.skip("BOARDTAPE_APP_IMAGE names no image")
    created = App()
    try:
        yield created
    finally:
        created.remove()
