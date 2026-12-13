from __future__ import annotations

import pytest

from eval.verify_relay_runtime import INGESTION_URL, SOC_URL, _api_bearer_token


def test_ingestion_api_uses_its_own_token_for_reads_and_writes(monkeypatch):
    monkeypatch.setenv("INGEST_API_TOKEN", "ingest-only-token")
    monkeypatch.setenv("SOC_API_TOKEN", "soc-write-token")
    monkeypatch.setenv("SOC_API_READ_TOKEN", "soc-read-token")

    assert _api_bearer_token(INGESTION_URL + "/api/v1/events", "GET") == "ingest-only-token"
    assert _api_bearer_token(INGESTION_URL + "/api/v1/events", "POST") == "ingest-only-token"


def test_soc_reads_and_writes_use_separate_tokens(monkeypatch):
    monkeypatch.setenv("INGEST_API_TOKEN", "ingest-only-token")
    monkeypatch.setenv("SOC_API_TOKEN", "soc-write-token")
    monkeypatch.setenv("SOC_API_READ_TOKEN", "soc-read-token")

    assert _api_bearer_token(SOC_URL + "/api/v1/incidents", "GET") == "soc-read-token"
    assert _api_bearer_token(SOC_URL + "/api/v1/records", "POST") == "soc-write-token"


def test_missing_service_token_fails_closed(monkeypatch):
    monkeypatch.delenv("INGEST_API_TOKEN", raising=False)
    monkeypatch.delenv("SOC_API_TOKEN", raising=False)
    monkeypatch.delenv("SOC_API_READ_TOKEN", raising=False)

    with pytest.raises(RuntimeError, match="INGEST_API_TOKEN is required"):
        _api_bearer_token(INGESTION_URL + "/api/v1/events", "GET")
    with pytest.raises(RuntimeError, match="SOC_API_READ_TOKEN is required"):
        _api_bearer_token(SOC_URL + "/api/v1/incidents", "GET")
    with pytest.raises(RuntimeError, match="SOC_API_TOKEN is required"):
        _api_bearer_token(SOC_URL + "/api/v1/records", "POST")


def test_service_token_is_not_attached_to_unknown_origin(monkeypatch):
    monkeypatch.setenv("INGEST_API_TOKEN", "ingest-only-token")
    with pytest.raises(RuntimeError, match="unknown API origin"):
        _api_bearer_token("https://example.invalid/api/v1/events", "GET")
