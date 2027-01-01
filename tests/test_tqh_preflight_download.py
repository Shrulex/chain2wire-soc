import hashlib
import io
import urllib.error

import pytest

from eval import preflight_tqh_c2


class _Response:
    def __init__(self, payload: bytes):
        self._stream = io.BytesIO(payload)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self._stream.close()

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)


def test_download_verified_retries_transient_gateway_timeout(monkeypatch, tmp_path):
    payload = b"verified dataset fixture"
    attempts = []
    responses = [
        urllib.error.HTTPError("https://zenodo.invalid/file", 504, "Gateway Timeout", {}, None),
        _Response(payload),
    ]

    def fake_urlopen(request, timeout):
        attempts.append((request.full_url, timeout))
        response = responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        return response

    monkeypatch.setattr(preflight_tqh_c2.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(preflight_tqh_c2.time, "sleep", lambda _seconds: None)

    result = preflight_tqh_c2.download_verified(
        "fixture.zip",
        hashlib.md5(payload).hexdigest(),
        tmp_path,
    )

    assert len(attempts) == 2
    assert attempts[0][1] == 90
    assert result["publisher_md5_actual"] == hashlib.md5(payload).hexdigest()
    assert result["sha256"] == hashlib.sha256(payload).hexdigest()
    assert (tmp_path / "fixture.zip").read_bytes() == payload
    assert not (tmp_path / "fixture.zip.part").exists()


def test_download_verified_tries_documented_api_then_direct_record_route(monkeypatch, tmp_path):
    payload = b"verified API fallback fixture"
    attempts = []

    def fake_urlopen(request, timeout):
        attempts.append((request.full_url, timeout))
        if len(attempts) <= 2:
            raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)
        return _Response(payload)

    monkeypatch.setattr(preflight_tqh_c2.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(preflight_tqh_c2.time, "sleep", lambda _seconds: None)

    result = preflight_tqh_c2.download_verified(
        "fixture.zip",
        hashlib.md5(payload).hexdigest(),
        tmp_path,
    )

    assert len(attempts) == 3
    assert attempts[0][0].startswith("https://zenodo.org/records/23905375/files/")
    assert attempts[1][0] == "https://zenodo.org/api/records/23905375/files/fixture.zip/content"
    assert attempts[2][0] == "https://zenodo.org/records/23905375/files/fixture.zip"
    assert all(timeout == 90 for _, timeout in attempts)
    assert result["url"] == attempts[2][0]
    assert result["publisher_md5_actual"] == hashlib.md5(payload).hexdigest()
    assert (tmp_path / "fixture.zip").read_bytes() == payload
    assert not (tmp_path / "fixture.zip.part").exists()


def test_download_verified_rejects_checksum_mismatch_without_promoting_partial_file(monkeypatch, tmp_path):
    payload = b"unexpected bytes"

    monkeypatch.setattr(
        preflight_tqh_c2.urllib.request,
        "urlopen",
        lambda _request, timeout: _Response(payload),
    )

    with pytest.raises(RuntimeError, match="publisher MD5 mismatch"):
        preflight_tqh_c2.download_verified("fixture.zip", "0" * 32, tmp_path)

    assert not (tmp_path / "fixture.zip").exists()
    assert not (tmp_path / "fixture.zip.part").exists()



def test_download_verified_uses_prior_immutable_record_only_after_expected_md5_matches(monkeypatch, tmp_path):
    payload = b"same publisher-verified archive from prior record version"
    attempts = []

    def fake_urlopen(request, timeout):
        attempts.append(request.full_url)
        if len(attempts) <= 9:
            raise urllib.error.HTTPError(request.full_url, 500, "Internal Server Error", {}, None)
        return _Response(payload)

    monkeypatch.setattr(preflight_tqh_c2.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(preflight_tqh_c2.time, "sleep", lambda _seconds: None)

    result = preflight_tqh_c2.download_verified(
        "fixture.zip",
        hashlib.md5(payload).hexdigest(),
        tmp_path,
    )

    assert len(attempts) == 10
    assert all("/23905375/" in url for url in attempts[:9])
    assert attempts[9] == "https://zenodo.org/records/22732327/files/fixture.zip?download=1"
    assert result["download_source_record_id"] == "22732327"
    assert result["publisher_md5_actual"] == hashlib.md5(payload).hexdigest()
    assert result["sha256"] == hashlib.sha256(payload).hexdigest()
