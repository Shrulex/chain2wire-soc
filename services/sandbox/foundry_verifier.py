"""Deterministic local-EVM exploit-verification adapter using Foundry.

The verifier executes only repository-owned Solidity fixtures. It never
broadcasts transactions, connects to a remote RPC, or accepts arbitrary Forge
commands or test names.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import time
from enum import Enum
from pathlib import Path
from typing import Any

from shared.schemas import InvariantResult, SandboxVerdict, VerificationVerdict


_ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_INVARIANT_RE = re.compile(
    r"CHAIN2WIRE_INVARIANT:(?P<invariant>[A-Za-z0-9_]+)\s+"
    r"(?P<before>\d+)\s+(?P<after>\d+)",
    re.MULTILINE,
)


class FoundryScenario(str, Enum):
    VULNERABLE_VAULT = "vulnerable_vault"
    PATCHED_VAULT = "patched_vault"


TEST_NAMES = {
    FoundryScenario.VULNERABLE_VAULT: "testVulnerableVaultAttackScenario",
    FoundryScenario.PATCHED_VAULT: "testPatchedVaultAttackScenario",
}
EXPECTED_INVARIANT_ID = "unauthorized_owner_balance"
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
FOUNDRY_PROJECT_DIR = (REPOSITORY_ROOT / "lab" / "solidity" / "sandbox-verifier").resolve()


def parse_invariant_output(output: str) -> tuple[str, int, int] | None:
    clean = _ANSI_RE.sub("", output)
    matches = list(_INVARIANT_RE.finditer(clean))
    if len(matches) != 1:
        return None
    match = matches[0]
    return (
        match.group("invariant"),
        int(match.group("before")),
        int(match.group("after")),
    )


class FoundryVerifier:
    harness_version = "foundry-local-verifier-0.1.0"

    def __init__(
        self,
        *,
        timeout_seconds: float = 60.0,
        evidence_dir: str | Path = "artifacts/sandbox",
        runner: Any | None = None,
    ) -> None:
        if not 1 <= timeout_seconds <= 180:
            raise ValueError("timeout_seconds must be between 1 and 180")
        # Never execute a caller-supplied Foundry project. This verifier is
        # intentionally pinned to the repository-owned synthetic fixtures.
        self.project_dir = FOUNDRY_PROJECT_DIR
        self.timeout_seconds = timeout_seconds
        self.evidence_dir = Path(evidence_dir)
        self.runner = runner or subprocess.run

    def verify(
        self,
        *,
        event_id: str,
        scenario_id: str,
        alert_id: str,
        scenario: FoundryScenario,
    ) -> SandboxVerdict:
        if not all(isinstance(value, str) and value.strip() for value in (event_id, alert_id, scenario_id)):
            raise ValueError("event_id, scenario_id, and alert_id are required")
        scenario = FoundryScenario(scenario)
        if not (self.project_dir / "foundry.toml").is_file():
            return self._harness_error(
                event_id, scenario_id, alert_id,
                "Foundry project is missing foundry.toml",
                execution_ms=0,
            )

        test_name = TEST_NAMES[scenario]
        command = [
            "forge",
            "test",
            "--match-test",
            test_name,
            "-vvvv",
            "--color",
            "never",
        ]
        environment = os.environ.copy()
        environment["NO_COLOR"] = "1"
        started = time.monotonic()
        timed_out = False
        process = None
        try:
            process = self.runner(
                command,
                cwd=str(self.project_dir),
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=self.timeout_seconds,
            )
            stdout = process.stdout or ""
            stderr = process.stderr or ""
            exit_code = int(process.returncode)
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", errors="replace")
            exit_code = None
        except FileNotFoundError:
            stdout = ""
            stderr = "Forge executable is not installed"
            exit_code = None
        except OSError as exc:
            stdout = ""
            stderr = f"{type(exc).__name__}: {str(exc)[:200]}"
            exit_code = None

        execution_ms = int((time.monotonic() - started) * 1000)
        case_key = hashlib.sha256(
            f"{event_id}:{scenario_id}:{scenario.value}".encode("utf-8")
        ).hexdigest()[:16]
        output = stdout + "\n" + stderr
        invariant = parse_invariant_output(output)

        if timed_out:
            verdict = VerificationVerdict.TIMEOUT
            error_summary = "forge test exceeded the configured wall-clock deadline"
        elif exit_code is None:
            verdict = VerificationVerdict.HARNESS_ERROR
            error_summary = stderr[:300] or "Forge could not be executed"
        elif exit_code != 0:
            verdict = VerificationVerdict.HARNESS_ERROR
            error_summary = f"forge test exited with status {exit_code}"
        elif invariant is None:
            verdict = VerificationVerdict.INCONCLUSIVE
            error_summary = "Forge completed but did not emit exactly one invariant record"
        elif invariant[0] != EXPECTED_INVARIANT_ID or invariant[1] <= 0:
            verdict = VerificationVerdict.INCONCLUSIVE
            error_summary = "Forge emitted an unexpected invariant ID or invalid owner-balance baseline"
        elif invariant[2] > invariant[1]:
            verdict = VerificationVerdict.INCONCLUSIVE
            error_summary = "owner-balance invariant increased unexpectedly"
        else:
            _invariant_id, before_value, after_value = invariant
            if after_value < before_value:
                verdict = VerificationVerdict.PASS_EXPLOIT
            else:
                verdict = VerificationVerdict.NO_EXPLOIT
            error_summary = None

        invariant_results = []
        if invariant is not None:
            invariant_id, before_value, after_value = invariant
            invariant_results.append(
                InvariantResult(
                    invariant_id=invariant_id,
                    description=(
                        "The vault's owner-controlled balance must not decrease "
                        "when an unprivileged depositor invokes the withdrawal flow."
                    ),
                    passed=after_value >= before_value,
                    before_value=str(before_value),
                    after_value=str(after_value),
                )
            )

        run_dir = self.evidence_dir / case_key
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "forge.stdout.txt").write_text(stdout, encoding="utf-8")
        (run_dir / "forge.stderr.txt").write_text(stderr, encoding="utf-8")

        result = SandboxVerdict(
            event_id=event_id,
            scenario_id=scenario_id,
            alert_id=alert_id,
            sandbox_type="foundry_local_evm",
            verdict=verdict,
            harness_version=self.harness_version,
            exit_code=exit_code,
            timed_out=timed_out,
            execution_ms=execution_ms,
            invariant_results=invariant_results,
            evidence_refs=[
                f"foundry://{case_key}/forge.stdout.txt",
                f"foundry://{case_key}/forge.stderr.txt",
            ],
            error_summary=error_summary,
        )
        (run_dir / "verdict.json").write_text(
            result.model_dump_json(indent=2) + "\n",
            encoding="utf-8",
        )
        return result

    def _harness_error(
        self,
        event_id: str,
        scenario_id: str,
        alert_id: str,
        message: str,
        *,
        execution_ms: int,
    ) -> SandboxVerdict:
        return SandboxVerdict(
            event_id=event_id,
            scenario_id=scenario_id,
            alert_id=alert_id,
            sandbox_type="foundry_local_evm",
            verdict=VerificationVerdict.HARNESS_ERROR,
            harness_version=self.harness_version,
            execution_ms=execution_ms,
            error_summary=message,
        )
