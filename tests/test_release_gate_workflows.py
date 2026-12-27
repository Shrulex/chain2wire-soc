"""Keep the immutable exact-main release gate executable on every main push."""
from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _required_workflow_names() -> set[str]:
    release_workflow = (ROOT / ".github/workflows/release-tag.yml").read_text(encoding="utf-8")
    section = release_workflow.split("    workflows:\n", 1)[1].split("    types:", 1)[0]
    configured = set(re.findall(r"(?m)^      - (.+?)\s*$", section))

    gate_script = (ROOT / "scripts/create_lab_release_tag.sh").read_text(encoding="utf-8")
    required_section = gate_script.split("required_workflows=(", 1)[1].split(")", 1)[0]
    required = set(re.findall(r'(?m)^\s+"([^"]+)"\s*$', required_section))

    assert configured == required, (
        "release-tag workflow_run subscriptions and exact-main script requirements must match; "
        f"missing subscriptions={sorted(required - configured)!r}, "
        f"unexpected subscriptions={sorted(configured - required)!r}"
    )
    assert len(required) == 15, "the release gate must retain its 15 explicit acceptance workflows"
    return required


def _push_block(workflow_text: str, workflow_name: str) -> str:
    lines = workflow_text.splitlines()
    try:
        start = lines.index("  push:")
    except ValueError as exc:
        raise AssertionError(f"{workflow_name} has no push trigger") from exc

    block: list[str] = []
    for line in lines[start + 1 :]:
        if line and not line.startswith(" "):
            break
        if re.match(r"^  [a-zA-Z_][a-zA-Z0-9_-]*:", line):
            break
        block.append(line)
    return "\n".join(block)


def test_all_release_gate_workflows_run_on_every_main_push() -> None:
    workflows = list((ROOT / ".github/workflows").glob("*.yml"))
    by_name: dict[str, tuple[Path, str]] = {}
    for path in workflows:
        text = path.read_text(encoding="utf-8")
        match = re.search(r"(?m)^name:\s*(.+?)\s*$", text)
        if match:
            by_name[match.group(1)] = (path, text)

    for name in sorted(_required_workflow_names()):
        assert name in by_name, f"release gate references missing workflow {name!r}"
        path, text = by_name[name]
        push = _push_block(text, name)
        assert re.search(r"(?m)^    branches: \[main\]$", push) or re.search(
            r"(?m)^      - main$", push
        ), f"{path} must run on main pushes"
        assert not re.search(r"(?m)^    paths(?:-ignore)?:", push), (
            f"{path} must not path-filter main pushes; the release gate requires an exact-SHA run "
            "for every acceptance workflow"
        )
