"""Keep every main-push acceptance workflow behind the immutable RC gate."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_DIR = ROOT / ".github" / "workflows"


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


def _required_workflow_names() -> set[str]:
    release_workflow = (WORKFLOW_DIR / "release-tag.yml").read_text(encoding="utf-8")
    section = release_workflow.split("    workflows:\n", 1)[1].split("    types:", 1)[0]
    configured = set(re.findall(r"(?m)^      - (.+?)\s*$", section))

    gate_script = (ROOT / "scripts" / "create_lab_release_tag.sh").read_text(encoding="utf-8")
    required_section = gate_script.split("required_workflows=(", 1)[1].split(")", 1)[0]
    required = set(re.findall(r'(?m)^\s+"([^"]+)"\s*$', required_section))

    assert required <= configured, (
        "all 15 required release gates must trigger the release evaluator; "
        f"missing subscriptions={sorted(required - configured)!r}"
    )
    assert len(required) == 15, "the release gate must retain its 15 explicit acceptance workflows"
    return required


def _main_push_workflow_names() -> set[str]:
    names: set[str] = set()
    for path in WORKFLOW_DIR.glob("*.yml"):
        text = path.read_text(encoding="utf-8")
        match = re.search(r"(?m)^name:\s*(.+?)\s*$", text)
        if not match:
            continue
        name = match.group(1)
        try:
            push = _push_block(text, name)
        except AssertionError:
            continue
        if re.search(r"(?m)^\s+branches:\s*.*\bmain\b", push) or re.search(
            r"(?m)^\s+- main\s*$", push
        ):
            names.add(name)
    return names


def test_every_main_push_workflow_retriggers_the_release_gate() -> None:
    release_workflow = (WORKFLOW_DIR / "release-tag.yml").read_text(encoding="utf-8")
    section = release_workflow.split("    workflows:\n", 1)[1].split("    types:", 1)[0]
    configured = set(re.findall(r"(?m)^      - (.+?)\s*$", section))
    required = _required_workflow_names()
    all_main_pushes = _main_push_workflow_names()

    assert required <= configured
    assert configured == all_main_pushes, (
        "the release evaluator must subscribe to every main-push workflow because its "
        "script waits for all push workflows, not just the 15 mandatory gates; "
        f"missing subscriptions={sorted(all_main_pushes - configured)!r}, "
        f"unexpected subscriptions={sorted(configured - all_main_pushes)!r}"
    )

    by_name: dict[str, tuple[Path, str]] = {}
    for path in WORKFLOW_DIR.glob("*.yml"):
        text = path.read_text(encoding="utf-8")
        match = re.search(r"(?m)^name:\s*(.+?)\s*$", text)
        if match:
            by_name[match.group(1)] = (path, text)

    for name in sorted(required):
        assert name in by_name, f"release gate references missing workflow {name!r}"
        path, text = by_name[name]
        push = _push_block(text, name)
        assert re.search(r"(?m)^\s+branches:\s*.*\bmain\b", push) or re.search(
            r"(?m)^\s+- main\s*$", push
        ), f"{path} must run on main pushes"
        assert not re.search(r"(?m)^\s+paths(?:-ignore)?:", push), (
            f"{path} must not path-filter main pushes; exact-SHA release evidence is mandatory"
        )


def test_release_gate_uses_a_new_immutable_prerelease_tag() -> None:
    release_workflow = (WORKFLOW_DIR / "release-tag.yml").read_text(encoding="utf-8")
    notes = (ROOT / "docs" / "release" / "V1.0.0_RC_NOTES.md").read_text(encoding="utf-8")
    script = (ROOT / "scripts" / "create_lab_release_tag.sh").read_text(encoding="utf-8")
    invocation = re.search(r'create_lab_release_tag\.sh[^\n]*"([^"]+)"\s*$', release_workflow, re.MULTILINE)
    publish_tag = re.search(r'^\s+tag="([^"]+)"$', release_workflow, re.MULTILINE)
    default_tag = re.search(r'TAG_NAME="\$\{2:-([^}]+)\}"', script)

    assert invocation and publish_tag and default_tag
    assert invocation.group(1) == publish_tag.group(1) == default_tag.group(1) == "v1.0.0-rc.7"
    assert notes.startswith("# Chain2Wire-SOC v1.0.0-rc.7")
    assert "git checkout v1.0.0-rc.7" in notes
    assert "git checkout v1.0.0-rc.5" not in notes
    assert "production" in notes.lower() and "NO-GO" in notes
