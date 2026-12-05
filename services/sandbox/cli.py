"""Command-line entry points for the fixed M4 verifier scenarios."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from services.sandbox.foundry_verifier import FoundryScenario, FoundryVerifier
from services.sandbox.package_verifier import DockerPackageVerifier, PackageFixture


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PACKAGE_CONTEXT = REPOSITORY_ROOT / "lab" / "sandbox"
DEFAULT_FOUNDRY_PROJECT = (
    REPOSITORY_ROOT / "lab" / "solidity" / "sandbox-verifier"
)


def _print_verdict(verdict) -> None:
    print(json.dumps(verdict.model_dump(mode="json"), indent=2, sort_keys=True))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run only Chain2Wire-SOC's fixed synthetic verification fixtures."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build = subparsers.add_parser("build-package-image")
    package = subparsers.add_parser("run-package")
    package.add_argument("--fixture", choices=[item.value for item in PackageFixture], required=True)
    package.add_argument("--event-id", required=True)
    package.add_argument("--scenario-id", required=True)
    package.add_argument("--alert-id", required=True)
    package.add_argument("--evidence-dir", default="artifacts/sandbox")

    foundry = subparsers.add_parser("run-foundry")
    foundry.add_argument("--scenario", choices=[item.value for item in FoundryScenario], required=True)
    foundry.add_argument("--event-id", required=True)
    foundry.add_argument("--scenario-id", required=True)
    foundry.add_argument("--alert-id", required=True)
    foundry.add_argument("--evidence-dir", default="artifacts/sandbox")

    args = parser.parse_args()
    if args.command == "build-package-image":
        verifier = DockerPackageVerifier()
        verifier.build_image(DEFAULT_PACKAGE_CONTEXT)
        print(json.dumps({"status": "image_built", "image": "chain2wire-sandbox-worker:local"}))
        return

    if args.command == "run-package":
        verifier = DockerPackageVerifier(
            evidence_dir=args.evidence_dir,
        )
        result = verifier.verify(
            event_id=args.event_id,
            scenario_id=args.scenario_id,
            alert_id=args.alert_id,
            fixture=PackageFixture(args.fixture),
        )
        _print_verdict(result)
        return

    verifier = FoundryVerifier(
        DEFAULT_FOUNDRY_PROJECT,
        evidence_dir=args.evidence_dir,
    )
    result = verifier.verify(
        event_id=args.event_id,
        scenario_id=args.scenario_id,
        alert_id=args.alert_id,
        scenario=FoundryScenario(args.scenario),
    )
    _print_verdict(result)


if __name__ == "__main__":
    main()
