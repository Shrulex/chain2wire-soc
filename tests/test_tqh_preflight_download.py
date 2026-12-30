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


def test_download_verified_does_not_retry_permanent_http_errors(monkeypatch, tmp_path):
    attempts = []

    def fake_urlopen(_request, timeout):
        attempts.append(timeout)
        raise urllib.error.HTTPError("https://zenodo.invalid/file", 404, "Not Found", {}, None)

    monkeypatch.setattr(preflight_tqh_c2.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(preflight_tqh_c2.time, "sleep", lambda _seconds: None)

    with pytest.raises(urllib.error.HTTPError) as error:
        preflight_tqh_c2.download_verified(
            "missing.zip",
            "0" * 32,
            tmp_path,
        )

    assert error.value.code == 404
    assert attempts == [90]
    assert not (tmp_path / "missing.zip").exists()
    assert not (tmp_path / "missing.zip.part").exists()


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
