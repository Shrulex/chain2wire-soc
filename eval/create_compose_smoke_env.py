"""Generate ephemeral, independent credentials for the GitHub-hosted Compose smoke.

The generated files are local to the runner, mode 0600, and must never be uploaded
as artifacts. This helper deliberately does not create production credentials.
"""
from __future__ import annotations

import os
import re
import secrets
import sys
from pathlib import Path


PLACEHOLDER = re.compile(r"replace_with_[A-Za-z0-9_]+")
REPEATED_HEX = re.compile(r"(.)\1{31,}")


def create(mode: str) -> Path:
    if mode not in {"demo", "live"}:
        raise ValueError("mode must be demo or live")
    template = Path(f".env.{mode}.example")
    output = Path(f".env.{mode}")
    if not template.is_file():
        raise FileNotFoundError(template)

    values: dict[str, str] = {}
    rendered: list[str] = []
    for line in template.read_text(encoding="utf-8").splitlines():
        if not line or line.lstrip().startswith("#") or "=" not in line:
            rendered.append(line)
            continue
        key, value = line.split("=", 1)
        if key == "KAFKA_CERT_GID":
            value = str(os.getgid())
        elif "replace_with_" in value:
            value = PLACEHOLDER.sub(lambda _match: secrets.token_hex(32), value)
        elif value.startswith("unused-") or REPEATED_HEX.fullmatch(value):
            value = secrets.token_hex(32)
        values[key] = value
        rendered.append(f"{key}={value}")

    if mode == "demo":
        # Keep the worker's runtime URL identical to the credentials used by
        # PostgreSQL and the API; the sample template's placeholder is replaced
        # by a single independently generated password.
        values["DEMO_DATABASE_URL"] = (
            "postgresql://"
            + values["DEMO_POSTGRES_RUNTIME_USER"]
            + ":"
            + values["DEMO_POSTGRES_RUNTIME_PASSWORD"]
            + "@demo-postgres:5432/"
            + values["DEMO_POSTGRES_DB"]
        )
    else:
        values["SOC_JWT_ISSUER"] = "https://ci.identity.example.test/"
        values["SOC_JWT_AUDIENCE"] = "chain2wire-live"

    final_lines: list[str] = []
    for line in rendered:
        if line.startswith("DEMO_DATABASE_URL=") and mode == "demo":
            final_lines.append(f"DEMO_DATABASE_URL={values['DEMO_DATABASE_URL']}")
        elif line.startswith("SOC_JWT_ISSUER=") and mode == "live":
            final_lines.append(f"SOC_JWT_ISSUER={values['SOC_JWT_ISSUER']}")
        elif line.startswith("SOC_JWT_AUDIENCE=") and mode == "live":
            final_lines.append(f"SOC_JWT_AUDIENCE={values['SOC_JWT_AUDIENCE']}")
        else:
            final_lines.append(line)

    output.write_text("\n".join(final_lines) + "\n", encoding="utf-8")
    output.chmod(0o600)

    # Fail closed if any sample token/password placeholder survived rendering.
    remaining = [
        key for key, value in values.items()
        if "replace_with_" in value or value.startswith("unused-") or REPEATED_HEX.fullmatch(value)
    ]
    if remaining:
        output.unlink(missing_ok=True)
        raise RuntimeError("unreplaced sample values remain: " + ", ".join(remaining))
    return output


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m eval.create_compose_smoke_env demo|live")
    path = create(sys.argv[1])
    print(f"Generated ephemeral {sys.argv[1].upper()} environment at {path} (mode 0600)")


if __name__ == "__main__":
    main()
