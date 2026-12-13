"""Run versioned LIVE PostgreSQL migrations as a deployment pre-step."""
from __future__ import annotations

import os

from services.live.postgres import apply_migrations
from services.live.settings import LiveSettings


def main() -> None:
    settings = LiveSettings.from_env()
    settings.validate(role="migrate")
    apply_migrations(settings.migration_database_url)
    from services.soc.migrate import apply_soc_migrations

    apply_soc_migrations(
        settings.migration_database_url,
        mode="live",
        schema="live",
    )
    print("LIVE PostgreSQL schema migrations applied.")


if __name__ == "__main__":
    main()
