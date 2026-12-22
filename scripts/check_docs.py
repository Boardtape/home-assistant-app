# SPDX-FileCopyrightText: 2026 The Boardtape contributors
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check the pages Home Assistant shows: nothing broken in its tabs (#266).

    python3 scripts/check_docs.py

Home Assistant shows the app's ``DOCS.md`` in the Documentation tab, its
``README.md`` in the app store, and its ``CHANGELOG.md`` when an update is
offered. It renders them without the repository's files beside them, so a
relative address resolves to nothing there. These pages carry no images at
all, which would also fetch from another site in the user's browser, and every
link is an absolute https address.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ("DOCS.md", "README.md", "CHANGELOG.md")
IMAGE = re.compile(r"!\[[^\]]*\]\(|<img\b|<picture\b|<svg\b", re.IGNORECASE)
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)[^)]*\)|<a\s[^>]*href=\"([^\"]+)\"", re.IGNORECASE)


def check(app: Path = ROOT / "boardtape") -> list[str]:
    problems: list[str] = []
    for name in PAGES:
        path = app / name
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text("utf-8").splitlines(), start=1):
            if IMAGE.search(line):
                problems.append(f"{name}:{number}: an image; these pages carry none")
            for match in LINK.finditer(line):
                target = match.group(1) or match.group(2)
                if not target.startswith("https://"):
                    problems.append(f"{name}:{number}: {target} is not an absolute https address")
    return problems


def main() -> None:
    problems = check()
    for problem in problems:
        print(f"docs check: {problem}", file=sys.stderr)
    if problems:
        sys.exit(1)
    print("docs check: no images and no relative links")


if __name__ == "__main__":
    main()
