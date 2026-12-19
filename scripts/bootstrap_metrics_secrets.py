#!/usr/bin/env python3
"""Create mode-isolated metrics scrape and Grafana administrator credentials.

Files are created once with exclusive-create semantics, private-primary-group permissions,
and fsync. Existing credentials are never overwritten or printed.
"""
from __future__ import annotations

import argparse
import os
import secrets
import stat
from pathlib import Path
from typing import Sequence


class SecretBootstrapError(RuntimeError):
    """Secret material could not be created safely."""


def create_secret_bundle(mode: str, directory: str | Path = ".local-secrets/observability") -> tuple[Path, Path]:
    if os.name != "posix":
        raise SecretBootstrapError(
            "run this bootstrap inside Linux or WSL so private primary-group POSIX secret permissions can be enforced"
        )
    selected = mode.strip().lower()
    if selected not in {"demo", "live"}:
        raise SecretBootstrapError("mode must be exactly demo or live")

    root = Path(directory).expanduser()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    if root.is_symlink() or not root.is_dir():
        raise SecretBootstrapError("secret directory must be a regular directory, not a symlink")
    if os.name == "posix":
        root.chmod(0o700)

    if os.geteuid() == 0 or os.getgid() == 0:
        raise SecretBootstrapError(
            "run as a non-root WSL/Linux user with a non-root private primary group"
        )

    group_read_permissions = stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP
    specifications = (
        (root / f"{selected}-metrics-token", secrets.token_urlsafe(48), group_read_permissions),
        (root / f"{selected}-grafana-admin", secrets.token_urlsafe(32), group_read_permissions),
    )
    created: list[Path] = []
    try:
        for path, value, permissions in specifications:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            descriptor = os.open(path, flags, permissions)
            created.append(path)
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(value + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            if os.name == "posix":
                path.chmod(permissions)
        if os.name == "posix":
            directory_fd = os.open(root, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    except FileExistsError as exc:
        for path in created:
            path.unlink(missing_ok=True)
        raise SecretBootstrapError(
            "a credential file already exists; refusing to overwrite or rotate it"
        ) from exc
    except Exception as exc:
        for path in created:
            path.unlink(missing_ok=True)
        raise SecretBootstrapError("could not create the metrics secret bundle safely") from exc
    return specifications[0][0], specifications[1][0]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("demo", "live"), required=True)
    parser.add_argument("--directory", default=".local-secrets/observability")
    args = parser.parse_args(argv)
    metrics_path, grafana_path = create_secret_bundle(args.mode, args.directory)
    print(f"Created mode-isolated secrets: {metrics_path}, {grafana_path}")
    print("Secret values were not displayed. Keep this directory private and out of version control.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
