from pathlib import Path
import zipfile

import pytest

from eval.preflight_tqh_c2 import FILES, EXPECTED_LICENSE, digest, safe_zip_members


def test_tqh_c2_preflight_is_pinned_to_small_cc_by_feature_label_archives():
    assert EXPECTED_LICENSE == "CC BY 4.0"
    assert set(FILES) == {
        "TQH-C2_features_v110.zip",
        "TQH-C2_features_D.zip",
        "TQH-C2_labels_v110.zip",
        "TQH-C2_labels_D.zip",
    }
    assert not any("pcap" in name.lower() for name in FILES)


def test_sha256_and_md5_digest_are_streamed(tmp_path: Path):
    path = tmp_path / "sample.bin"
    path.write_bytes(b"chain2wire")
    assert len(digest(path, "sha256")) == 64
    assert len(digest(path, "md5")) == 32


def test_zip_preflight_rejects_parent_traversal(tmp_path: Path):
    archive_path = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("../escape.txt", "unsafe")
    with zipfile.ZipFile(archive_path) as archive:
        with pytest.raises(RuntimeError, match="unsafe archive path"):
            safe_zip_members(archive)
