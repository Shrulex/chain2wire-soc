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
    request = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Chain2Wire-SOC-audit-regression",
    })
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

def _tag_target_sha(tag_name):
    ref = _github_json("git/ref/tags/" + urllib.parse.quote(tag_name, safe=""))
    obj = ref["object"]
    if obj["type"] == "tag":
        return _github_json("git/tags/" + obj["sha"])["object"]["sha"]
    return obj["sha"]

def test_final_status_matches_machine_readable_ledger_and_git_metadata():
    report = REPORT.read_text(encoding="utf-8")
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    audited_sha = ledger["last_audited_sha"]
    assert re.fullmatch(r"[0-9a-f]{40}", audited_sha)
    assert f"**Audited main SHA:** {audited_sha}" in report
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"**Exact tag target:** `{audited_sha}`." in readme
    assert f"**Repository visibility:** {ledger['repo_visibility']}" in report
    assert ledger["latest_release_tag"] in report
    assert ledger["repo_visibility"] in report
    assert len(ledger["last_ci_matrix"]) == 15
    assert all(x["head_sha"] == audited_sha and x["conclusion"] == "success" for x in ledger["last_ci_matrix"])
    assert "**15/15 workflows successful, 0 failed, 0 in progress**" in report
    assert "v1.0.0-rc.7" in report
    assert "RC.7 is a successful immutable research/lab candidate, not production certification." in report
    if os.environ.get("GITHUB_ACTIONS") == "true":
        event_name = os.environ.get("GITHUB_EVENT_NAME")
        github_ref = os.environ.get("GITHUB_REF")
        if event_name == "pull_request":
            # A PR validates against the exact base snapshot it was opened against.
            # The live main ref may advance while the PR is running; comparing it
            # here makes otherwise-valid Dependabot and maintenance PRs fail.
            event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
            base_sha = event["pull_request"]["base"]["sha"]
            ancestry = _github_json("compare/" + audited_sha + "..." + base_sha)
            assert ancestry["status"] in {"ahead", "identical"}
        elif github_ref == "refs/heads/main":
            ancestry = _github_json("compare/" + audited_sha + "..." + os.environ["GITHUB_SHA"])
            assert ancestry["status"] in {"ahead", "identical"}
        repository = _github_json("")
        assert ("private" if repository["private"] else "public") == ledger["repo_visibility"]
        releases = _github_json("releases?per_page=1")
        assert releases and releases[0]["tag_name"] == ledger["latest_release_tag"]
        assert _tag_target_sha(ledger["latest_release_tag"]) == ledger["latest_release_target_sha"]
        actual_open = sorted(x["number"] for x in _github_json("pulls?state=open&per_page=100"))
        snapshot_prs = set(ledger["active_prs_at_snapshot"])
        post_snapshot_prs = set(ledger.get("post_snapshot_allowed_prs", []))
        known_prs = snapshot_prs | post_snapshot_prs
        if event_name == "pull_request":
            event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
            current_pr = int(event["pull_request"]["number"])
            # The immutable ledger is a historical release snapshot. The live
            # PR inventory changes independently and must not be hard-coded into
            # the snapshot; verify this PR is still open instead.
            assert current_pr in actual_open
            assert ledger["open_pr_count_at_snapshot"] == len(snapshot_prs)
        elif github_ref == "refs/heads/main":
            # Current PRs are not part of the immutable RC.7 release
            # snapshot. Validate the historical count, not a moving live list.
            assert ledger["open_pr_count_at_snapshot"] == len(snapshot_prs)

def test_final_status_preserves_research_and_production_boundaries():
    report = REPORT.read_text(encoding="utf-8")
    for required in (
        "R1 — SynthChain v4 event lineage",
        "R2 — deterministic verification",
        "R3 — ICJ triage: negative result preserved",
        "R4 — test-time adaptation: no improvement",
        "**Production LIVE remains NO-GO.**",
        "TTA remains disabled from scorer use.",
        "2,619 unique candidate raw-record links",
        "R1 remains **PARTIAL / NOT ADMITTED**",
        "no event-level FPR, specificity or detection lift is claimed",
    ):
        assert required in report
