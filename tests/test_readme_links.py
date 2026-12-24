import re
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]


def test_readme_relative_links_resolve_inside_repository():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    targets = re.findall(r"\]\(([^)]+)\)", readme)
    missing = []
    for target in targets:
        target = target.strip().strip("<>")
        if target.startswith(("#", "http://", "https://", "mailto:", "data:")):
            continue
        path = unquote(target.split("#", 1)[0].split("?", 1)[0])
        if path and not (ROOT / path).exists():
            missing.append(target)
    assert not missing, f"README contains broken relative links: {missing}"
