#!/usr/bin/env python3
"""Select the next numeric research/lab release-candidate tag."""

from __future__ import annotations

import re
import subprocess
from collections.abc import Iterable

_TAG_PATTERN = re.compile(r"^v1\\.0\\.0-rc\\.(\\d+)$")


def next_release_tag(existing_tags: Iterable[str]) -> str:
    """Return the next v1.0.0-rc.N tag using numeric, not lexical, ordering."""
    versions = []
    for tag in existing_tags:
        match = _TAG_PATTERN.fullmatch(tag)
        if match:
            versions.append(int(match.group(1)))
    return f"v1.0.0-rc.{max(versions, default=0) + 1}"


def main() -> int:
    result = subprocess.run(
        ["git", "tag", "--list", "v1.0.0-rc.*"],
        check=True,
        capture_output=True,
        text=True,
    )
    print(next_release_tag(result.stdout.splitlines()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
