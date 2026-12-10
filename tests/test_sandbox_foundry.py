import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from services.sandbox import foundry_verifier as foundry_verifier_module
from services.sandbox.foundry_verifier import (
    FoundryScenario,
    FoundryVerifier,
    parse_invariant_output,
)
from shared.schemas import VerificationVerdict


class FakeForgeRunner:
    def __init__(self, *, stdout="", stderr="", returncode=0, timeout=False):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode
        self.timeout = timeout
        self.calls = []

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        if self.timeout:
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return SimpleNamespace(
            stdout=self.stdout,
            stderr=self.stderr,
            returncode=self.returncode,
        )


@pytest.fixture
def foundry_project(tmp_path, monkeypatch):
    (tmp_path / "foundry.toml").write_text("[profile.default]\n", encoding="utf-8")
    # Substitute a temporary fixture in unit tests; production exposes no path override.
    monkeypatch.setattr(foundry_verifier_module, "FOUNDRY_PROJECT_DIR", tmp_path.resolve())
    return tmp_path



def test_foundry_verifier_is_pinned_to_repository_owned_fixture():
    expected = (
        Path(__file__).resolve().parents[1]
        / "lab"
        / "solidity"
        / "sandbox-verifier"
    ).resolve()
    assert foundry_verifier_module.FOUNDRY_PROJECT_DIR == expected


def test_foundry_verifier_does_not_accept_a_caller_supplied_project(tmp_path):
    with pytest.raises(TypeError):
        FoundryVerifier(tmp_path)


def test_missing_pinned_project_returns_harness_error_without_running_forge(
    tmp_path, monkeypatch
):
    missing_project = tmp_path / "not-a-foundry-project"
    monkeypatch.setattr(
        foundry_verifier_module, "FOUNDRY_PROJECT_DIR", missing_project
    )
    runner = FakeForgeRunner()
    verifier = FoundryVerifier(runner=runner)
    result = verifier.verify(
        event_id="event-missing-project",
        scenario_id="scenario-missing-project",
        alert_id="alert-missing-project",
        scenario=FoundryScenario.VULNERABLE_VAULT,
    )
    assert result.verdict == VerificationVerdict.HARNESS_ERROR
    assert runner.calls == []


def test_parse_foundry_invariant_from_single_line_or_multiline_output():
    assert parse_invariant_output(
        "CHAIN2WIRE_INVARIANT:unauthorized_owner_balance 200 100"
    ) == ("unauthorized_owner_balance", 200, 100)

    assert parse_invariant_output(
        "Logs:\n  CHAIN2WIRE_INVARIANT:unauthorized_owner_balance\n    200\n    200\n"
    ) == ("unauthorized_owner_balance", 200, 200)


def test_foundry_verifier_rejects_an_unexpected_invariant_id(foundry_project):
    runner = FakeForgeRunner(
        stdout="CHAIN2WIRE_INVARIANT:unexpected_balance 200 100"
    )
    result = FoundryVerifier(runner=runner).verify(
        event_id="event-unexpected-marker",
        scenario_id="scenario-unexpected-marker",
        alert_id="alert-unexpected-marker",
        scenario=FoundryScenario.VULNERABLE_VAULT,
    )

    assert result.verdict == VerificationVerdict.INCONCLUSIVE
    assert "unexpected invariant ID" in result.error_summary


def test_parser_rejects_missing_or_ambiguous_invariant():
    assert parse_invariant_output("Forge completed successfully") is None
    assert parse_invariant_output(
        "CHAIN2WIRE_INVARIANT:a 1 0\nCHAIN2WIRE_INVARIANT:b 1 1"
    ) is None


def test_vulnerable_vault_balance_drop_becomes_pass_exploit(foundry_project, tmp_path):
    runner = FakeForgeRunner(
        stdout="CHAIN2WIRE_INVARIANT:unauthorized_owner_balance 2000000000000000000 1000000000000000000"
    )
    verifier = FoundryVerifier(
        runner=runner,
        evidence_dir=tmp_path / "evidence",
    )
    result = verifier.verify(
        event_id="event-vuln",
        scenario_id="scenario-vuln",
        alert_id="alert-vuln",
        scenario=FoundryScenario.VULNERABLE_VAULT,
    )

    assert result.verdict == VerificationVerdict.PASS_EXPLOIT
    assert result.invariant_results[0].passed is False
    command, options = runner.calls[0]
    assert command[:3] == ["forge", "test", "--match-test"]
    assert command[3] == "testVulnerableVaultAttackScenario"
    assert "broadcast" not in command
    assert "rpc-url" not in command
    assert options["cwd"] == str(foundry_project.resolve())


def test_patched_vault_preserved_owner_balance_becomes_no_exploit(foundry_project):
    runner = FakeForgeRunner(
        stdout="CHAIN2WIRE_INVARIANT:unauthorized_owner_balance\n2000000000000000000\n2000000000000000000"
    )
    verifier = FoundryVerifier(runner=runner)
    result = verifier.verify(
        event_id="event-patched",
        scenario_id="scenario-patched",
        alert_id="alert-patched",
        scenario=FoundryScenario.PATCHED_VAULT,
    )

    assert result.verdict == VerificationVerdict.NO_EXPLOIT
    assert result.invariant_results[0].passed is True


def test_forge_compile_or_test_failure_becomes_harness_error(foundry_project):
    runner = FakeForgeRunner(stderr="solc compile error", returncode=1)
    result = FoundryVerifier(runner=runner).verify(
        event_id="event-compile",
        scenario_id="scenario-compile",
        alert_id="alert-compile",
        scenario=FoundryScenario.VULNERABLE_VAULT,
    )

    assert result.verdict == VerificationVerdict.HARNESS_ERROR
    assert "status 1" in result.error_summary


def test_forge_timeout_becomes_timeout_verdict(foundry_project):
    runner = FakeForgeRunner(timeout=True)
    result = FoundryVerifier(runner=runner, timeout_seconds=2).verify(
        event_id="event-timeout",
        scenario_id="scenario-timeout",
        alert_id="alert-timeout",
        scenario=FoundryScenario.VULNERABLE_VAULT,
    )

    assert result.verdict == VerificationVerdict.TIMEOUT
    assert result.timed_out is True


def test_successful_forge_run_without_invariant_becomes_inconclusive(foundry_project):
    runner = FakeForgeRunner(stdout="Suite result: ok. 1 passed; 0 failed")
    result = FoundryVerifier(runner=runner).verify(
        event_id="event-no-marker",
        scenario_id="scenario-no-marker",
        alert_id="alert-no-marker",
        scenario=FoundryScenario.PATCHED_VAULT,
    )

    assert result.verdict == VerificationVerdict.INCONCLUSIVE


@pytest.mark.skipif(
    __import__("os").environ.get("CHAIN2WIRE_FORGE_INTEGRATION") != "1",
    reason="requires Foundry; enabled in M4 integration workflow",
)
@pytest.mark.parametrize(
    ("scenario", "expected"),
    [
        (FoundryScenario.VULNERABLE_VAULT, VerificationVerdict.PASS_EXPLOIT),
        (FoundryScenario.PATCHED_VAULT, VerificationVerdict.NO_EXPLOIT),
    ],
)
def test_real_foundry_vault_verification(scenario, expected, tmp_path):
    import os

    verifier = FoundryVerifier(
        evidence_dir=os.environ.get("CHAIN2WIRE_EVIDENCE_DIR", str(tmp_path / "evidence")),
    )
    result = verifier.verify(
        event_id=f"ci-{scenario.value}",
        scenario_id=f"ci-{scenario.value}",
        alert_id=f"ci-{scenario.value}",
        scenario=scenario,
    )
    assert result.verdict == expected
    assert result.invariant_results
