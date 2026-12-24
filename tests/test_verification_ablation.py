from eval.run_deterministic_verification_ablation import _execution_oracle, evaluate_scenarios
from services.sandbox.foundry_verifier import FoundryScenario
from services.sandbox.package_verifier import PackageFixture
import hashlib
import json


def _rows():
    return [
        {
            "scenario_id": "attack-correlated", "ground_truth_attack": True,
            "code_score": 0.85, "flow_score": 0.82,
            "explicit_cross_layer_edge": True,
            "forge_verdict": "PASS_EXPLOIT", "strace_verdict": "PASS_EXPLOIT",
        },
        {
            "scenario_id": "attack-provenance-mismatch", "ground_truth_attack": True,
            "code_score": 0.80, "flow_score": 0.80,
            "explicit_cross_layer_edge": False,
            "forge_verdict": "PASS_EXPLOIT", "strace_verdict": "PASS_EXPLOIT",
        },
        {
            "scenario_id": "benign-correlated", "ground_truth_attack": False,
            "code_score": 0.12, "flow_score": 0.18,
            "explicit_cross_layer_edge": True,
            "forge_verdict": "NO_EXPLOIT", "strace_verdict": "NO_EXPLOIT",
        },
        {
            "scenario_id": "benign-flow-noise", "ground_truth_attack": False,
            "code_score": 0.10, "flow_score": 0.90,
            "explicit_cross_layer_edge": False,
            "forge_verdict": "NO_EXPLOIT", "strace_verdict": "NO_EXPLOIT",
        },
    ]


def test_verification_ablation_compares_all_four_conditions_on_same_cases():
    result = evaluate_scenarios(_rows())

    assert result["score_only"] == {
        "samples": 4, "tp": 2, "fp": 1, "fn": 0, "tn": 1,
        "precision": 2 / 3, "recall": 1.0, "f1": 0.8,
        "false_positive_rate": 0.5, "accuracy": 0.75,
    }
    assert result["provenance_only_plus_score"]["tp"] == 1
    assert result["provenance_only_plus_score"]["fn"] == 1
    assert result["deterministic_verification_only"]["tp"] == 2
    assert result["deterministic_verification_only"]["fp"] == 0
    assert result["provenance_plus_deterministic_verification"]["fn"] == 1
    assert [row["scenario_id"] for row in result["prediction_rows"]] == [
        "attack-correlated", "attack-provenance-mismatch",
        "benign-correlated", "benign-flow-noise",
    ]


def test_verification_ablation_rejects_empty_or_misaligned_inputs():
    import pytest

    with pytest.raises(ValueError, match="non-empty"):
        evaluate_scenarios([])



def _write_runtime_evidence(tmp_path, forge_event, forge_scenario, strace_event, strace_fixture, before, after, transferred_bytes):
    forge_key = hashlib.sha256(
        f"{forge_event}:{forge_event}:{forge_scenario.value}".encode()
    ).hexdigest()[:16]
    forge_dir = tmp_path / "foundry" / forge_key
    forge_dir.mkdir(parents=True)
    (forge_dir / "forge.stdout.txt").write_text(
        f"CHAIN2WIRE_INVARIANT:unauthorized_owner_balance {before} {after}\\n",
        encoding="utf-8",
    )
    (forge_dir / "forge.stderr.txt").write_text("", encoding="utf-8")

    strace_key = hashlib.sha256(
        f"{strace_event}:{strace_event}:{strace_fixture.value}".encode()
    ).hexdigest()[:16]
    strace_dir = tmp_path / "docker" / strace_key
    strace_dir.mkdir(parents=True)
    events = []
    if transferred_bytes:
        events.append({
            "path": "/upload",
            "bytes_received": transferred_bytes,
            "sha256": "a" * 64,
        })
    (strace_dir / "sinkhole.events.jsonl").write_text(
        "".join(json.dumps(item) + "\\n" for item in events),
        encoding="utf-8",
    )
    return tmp_path / "foundry", tmp_path / "docker"


def test_execution_oracle_derives_attack_from_raw_foundry_invariant_and_sinkhole_bytes(tmp_path):
    foundry_dir, docker_dir = _write_runtime_evidence(
        tmp_path, "forge-attack", FoundryScenario.VULNERABLE_VAULT,
        "strace-upload", PackageFixture.SINKHOLE_UPLOAD,
        before=100, after=10, transferred_bytes=24,
    )
    result = _execution_oracle(
        foundry_dir, docker_dir,
        forge_event_id="forge-attack", forge_scenario=FoundryScenario.VULNERABLE_VAULT,
        strace_event_id="strace-upload", strace_fixture=PackageFixture.SINKHOLE_UPLOAD,
    )
    assert result["ground_truth_attack"] is True
    assert result["forge_invariant_before"] == 100
    assert result["forge_invariant_after"] == 10
    assert result["sinkhole_bytes_received"] == 24
    assert len(result["forge_stdout_sha256"]) == 64


def test_execution_oracle_marks_patched_or_no_transfer_as_benign(tmp_path):
    foundry_dir, docker_dir = _write_runtime_evidence(
        tmp_path, "forge-patched", FoundryScenario.PATCHED_VAULT,
        "strace-benign", PackageFixture.BENIGN,
        before=100, after=100, transferred_bytes=0,
    )
    result = _execution_oracle(
        foundry_dir, docker_dir,
        forge_event_id="forge-patched", forge_scenario=FoundryScenario.PATCHED_VAULT,
        strace_event_id="strace-benign", strace_fixture=PackageFixture.BENIGN,
    )
    assert result["ground_truth_attack"] is False
    assert result["sinkhole_bytes_received"] == 0
