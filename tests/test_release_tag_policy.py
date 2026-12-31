from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_lab_release_tag_is_gated_by_all_mainline_acceptance_workflows():
    workflow = (ROOT / ".github/workflows/release-tag.yml").read_text(encoding="utf-8")
    script = (ROOT / "scripts/create_lab_release_tag.sh").read_text(encoding="utf-8")

    required = (
        "Chain2Wire-SOC CI",
        "Live CISA KEV feed compatibility",
        "Chain2Wire-SOC Dependency Security Audit",
        "Dual-runtime Compose integration",
        "TQH-C2 held-out flow interaction GraphSAGE evaluation",
        "TQH-C2 held-out encrypted-flow TTA evaluation",
        "Bastet real-data text-only vs ICJ triage evaluation",
        "Three-broker Redpanda HA and failover acceptance",
        "Off-host encrypted PostgreSQL backup and cross-runner restore",
        "Clean-clone release reproducibility",
        "Local LIVE TLS reverse-proxy acceptance",
        "Keycloak OIDC identity lifecycle and RBAC integration",
        "Deterministic verification provenance ablation",
        "Kubernetes LIVE manifest validation",
        "Chain2Wire-SOC optional GNN model tests",
    )
    for name in required:
        assert f"- {name}" in workflow
        assert f'"{name}"' in script

    assert "refs/tags/$TAG_NAME" in script
    assert 'if [[ "$existing" != "$TARGET_SHA" ]]' in script
    assert "Refusing to tag stale main commit" in script
    assert 'open_prs' in script
    assert 'EXPECTED_BRANCH" != "main"' in script
    assert "R2: independent verifier ground truth remains an external research blocker." not in script
    assert "sort_by([.run_number, .run_attempt])" in script
    assert "latest_conclusion" in script
    assert 'if [[ "$latest_conclusion" != "success" ]]' in script
    assert 'latest_status' in script
    assert "success_count" not in script
    assert "not a production certification" in script
    assert "preserving its published metadata and notes" in workflow


def test_release_candidate_helper_does_not_rely_on_lexical_tag_sorting():
    helper = (ROOT / "scripts" / "next_lab_release_tag.py").read_text(encoding="utf-8")
    assert "max(versions" in helper
    assert "_TAG_PATTERN.fullmatch(tag)" in helper
