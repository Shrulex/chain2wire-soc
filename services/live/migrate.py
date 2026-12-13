"""Run versioned LIVE PostgreSQL migrations as a deployment pre-step."""
from __future__ import annotations

import os

from services.live.postgres import apply_migrations
from services.live.settings import LiveSettings


def main() -> None:
    settings = LiveSettings.from_env()
    settings.validate(role="migrate")
    apply_migrations(settings.migration_database_url)
    print("LIVE PostgreSQL schema migrations applied.")


if __name__ == "__main__":
    main()
