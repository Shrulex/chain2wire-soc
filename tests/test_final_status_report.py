import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "docs" / "FINAL_PROJECT_STATUS_AND_VERDICT.md"
LEDGER = ROOT / "docs" / "AUTONOMOUS_STATE_LEDGER.json"


def _github_json(path):
    repo = os.environ["GITHUB_REPOSITORY"]
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        pytest.skip("GitHub metadata checks require the read-only Actions token")
    url = "https://api.github.com/repos/" + repo
    if path:
        url += "/" + path.lstrip("/")
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Chain2Wire-SOC-audit-regression",
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def _tag_target_sha(tag_name):
    ref = _github_json("git/ref/tags/" + urllib.parse.quote(tag_name, safe=""))
    obj = ref["object"]
    if obj["type"] == "tag":
        tag_obj = _github_json("git/tags/" + obj["sha"])
        return tag_obj["object"]["sha"]
    return obj["sha"]


def test_final_status_matches_machine_readable_ledger_and_git_metadata():
    report = REPORT.read_text(encoding="utf-8")
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    audited_sha = ledger["last_audited_sha"]
    assert re.fullmatch(r"[0-9a-f]{40}", audited_sha)
    assert f"**Audited main SHA:** `{audited_sha}`" in report
    assert ledger["latest_release_tag"] in report
    assert ledger["repo_visibility"] in report
    assert len(ledger["last_ci_matrix"]) == 19
    assert all(item["head_sha"] == audited_sha for item in ledger["last_ci_matrix"])
    assert "**18 success, 0 failure, 1 in progress**" in report

    # Verify current repository metadata directly in Actions, not against copied prose.
    if os.environ.get("GITHUB_ACTIONS") == "true":
        if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
            main_ref = _github_json("git/ref/heads/main")
            assert main_ref["object"]["sha"] == audited_sha
        elif os.environ.get("GITHUB_REF") == "refs/heads/main":
            current_sha = os.environ["GITHUB_SHA"]
            commit = _github_json("commits/" + current_sha)
            assert commit["parents"] and commit["parents"][0]["sha"] == audited_sha
        repository = _github_json("")
        actual_visibility = "private" if repository["private"] else "public"
        assert actual_visibility == ledger["repo_visibility"]

        releases = _github_json("releases?per_page=1")
        assert releases and releases[0]["tag_name"] == ledger["latest_release_tag"]
        assert _tag_target_sha(ledger["latest_release_tag"]) == ledger["latest_release_target_sha"]

        open_prs = _github_json("pulls?state=open&per_page=100")
        actual_open_numbers = sorted(item["number"] for item in open_prs)
        if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
            event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
            current_pr_number = int(event["pull_request"]["number"])
            assert actual_open_numbers == [current_pr_number]
            assert ledger["active_prs_at_snapshot"] == []
            assert ledger["open_pr_count_at_snapshot"] == 0
        elif os.environ.get("GITHUB_REF") == "refs/heads/main":
            assert actual_open_numbers == sorted(ledger["active_prs"])
            assert len(actual_open_numbers) == ledger["expected_open_pr_count_after_merge"]


def test_final_status_preserves_research_and_production_boundaries():
    report = REPORT.read_text(encoding="utf-8")
    for required in (
        "R1 — adapter verified; paired experiment BLOCKED_EXTERNAL",
        "R2 — BLOCKED_EXTERNAL",
        "R3 — NEGATIVE_RESULT_VERIFIED",
        "R4 — NEGATIVE_RESULT_VERIFIED",
        "Production LIVE remains **NO-GO**",
        "tta_adapted=false",
        "2,152 `IOC_POSITIVE`",
        "685 non-literal `UNKNOWN`",
        "4 blank `UNKNOWN`",
        "78 Parquet `UNKNOWN`",
        "no event-level experiment, FPR, specificity or detector lift is claimed",
    ):
        assert required in report
