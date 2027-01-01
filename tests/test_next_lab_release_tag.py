from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "next_lab_release_tag.py"
SPEC = importlib.util.spec_from_file_location("next_lab_release_tag", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_next_tag_uses_numeric_order_and_skips_nonmatching_tags():
    assert MODULE.next_release_tag(
        ["v1.0.0-rc.7", "v1.0.0-rc.9", "v1.0.0-rc.10", "v1.0.0", "v1.1.0-rc.99"]
    ) == "v1.0.0-rc.11"


def test_first_candidate_is_rc1_when_no_prior_candidate_exists():
    assert MODULE.next_release_tag([]) == "v1.0.0-rc.1"


def test_malformed_candidate_suffixes_are_ignored():
    assert MODULE.next_release_tag(
        ["v1.0.0-rc.latest", "v1.0.0-rc.-1", "v1.0.0-rc.2-extra"]
    ) == "v1.0.0-rc.1"
