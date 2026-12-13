from __future__ import annotations

import pytest

from services.live.settings import LiveSettings
from services.soc.main import create_app


def test_sqlite_soc_app_refuses_live_runtime_mode(monkeypatch):
    monkeypatch.setenv("SOC_MODE", "live")
    monkeypatch.delenv("SOC_DEMO_MODE", raising=False)
    with pytest.raises(RuntimeError, match=r"SOC_MODE=live.*services.live.main"):
        create_app(enable_write_rate_limit=False)


def test_explicit_demo_mode_is_interactive_unless_read_only_is_requested(monkeypatch):
    monkeypatch.setenv("SOC_MODE", "demo")
    monkeypatch.delenv("SOC_DEMO_MODE", raising=False)
    monkeypatch.delenv("SOC_READ_ONLY", raising=False)
    app = create_app(enable_write_rate_limit=False)
    assert app.state.demo_mode is True
    assert app.state.interactive_demo_mode is True
    assert app.state.read_only is False
    app.state.store.close()


def test_legacy_hosted_demo_mode_keeps_read_only_default(monkeypatch):
    monkeypatch.delenv("SOC_MODE", raising=False)
    monkeypatch.setenv("SOC_DEMO_MODE", "true")
    monkeypatch.delenv("SOC_READ_ONLY", raising=False)
    app = create_app(enable_write_rate_limit=False)
    assert app.state.demo_mode is True
    assert app.state.interactive_demo_mode is False
    assert app.state.read_only is True
    app.state.store.close()


def test_invalid_soc_mode_fails_closed(monkeypatch):
    monkeypatch.setenv("SOC_MODE", "staging")
    with pytest.raises(ValueError, match="SOC_MODE"):
        create_app(enable_write_rate_limit=False)


def test_live_settings_prefers_soc_mode_and_rejects_demo_mode():
    migrate_env = {
        "SOC_MODE": "live",
        "LIVE_MIGRATION_DATABASE_URL": "postgresql://migrator:secret@db.example:5432/live",
    }
    LiveSettings.from_env(migrate_env).validate(role="migrate")

    demo_env = {
        "SOC_MODE": "demo",
        "LIVE_MIGRATION_DATABASE_URL": "postgresql://migrator:secret@db.example:5432/live",
    }
    with pytest.raises(RuntimeError, match="SOC_MODE=live"):
        LiveSettings.from_env(demo_env).validate(role="migrate")


def test_live_settings_retains_legacy_chain2wire_mode_fallback():
    settings = LiveSettings.from_env({
        "CHAIN2WIRE_MODE": "LIVE",
        "LIVE_MIGRATION_DATABASE_URL": "postgresql://migrator:secret@db.example:5432/live",
    })
    settings.validate(role="migrate")
