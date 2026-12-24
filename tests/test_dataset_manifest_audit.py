import pytest

from eval.verify_dataset_manifest import audit_manifest_text


def _manifest_row(name, license_text="CC BY 4.0", digest="a" * 64):
    return (
        f"| {name} | controlled scope | v1 | {license_text} | {digest} | "
        "labels scoped | group split | **Admitted** for limited evaluation only |"
    )


def _manifest(*rows):
    return "\n".join([
        "| Dataset | Intended role | Version / release | License | SHA-256 | Labels verified? | Split manifest | Status / limitations |",
        "|---|---|---|---|---|---|---|---|",
        *rows,
        "",
        "central cross-layer provenance claim remains unproven",
        "R1_GNN_CESNET_TEMPORAL_CALIBRATION_RESULTS_2026-12-24.md",
        "R2_GROUND_TRUTH_ADMISSION_GATE.md",
        "R3_BASTET_LARGER_SPLIT_JUDGE_COLLAPSE_2026-12-24.md",
        "R4_CAUSAL_TTA_AND_POISONING_RESULTS_2026-12-24.md",
    ])


def test_manifest_audit_accepts_admitted_rows_with_license_hash_and_evidence_refs():
    report = audit_manifest_text(_manifest(
        _manifest_row("TQH-C2"),
        _manifest_row("CESNET-QUIC22"),
    ))
    assert report["dataset_table_rows"] == 2
    assert report["admitted_rows_audited"] == 2
    assert report["r1_r4_evidence_references"] == 4


@pytest.mark.parametrize(
    ("license_text", "digest", "message"),
    [
        ("Unresolved licence", "a" * 64, "unresolved/unknown licence"),
        ("CC BY 4.0", "not acquired", "no 64-character SHA-256"),
    ],
)
def test_manifest_audit_rejects_admitted_rows_without_rights_or_hash(
    license_text, digest, message
):
    with pytest.raises(ValueError, match=message):
        audit_manifest_text(_manifest(_manifest_row("bad-dataset", license_text, digest)))
