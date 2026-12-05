"""Command-line graph extraction without executing source artifacts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from services.graph_ml.project import extract_file_graph


def extract(args: argparse.Namespace) -> None:
    path = Path(args.file)
    if not path.is_file():
        raise FileNotFoundError(path)
    source = path.read_text(encoding="utf-8", errors="strict")
    graph = extract_file_graph(path.as_posix(), source)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(graph.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(graph.summary(), indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract a typed Chain2Wire code graph; never execute the input."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    extract_parser = subparsers.add_parser("extract", help="extract one source or package manifest")
    extract_parser.add_argument("--file", required=True)
    extract_parser.add_argument("--output", required=True)
    extract_parser.set_defaults(handler=extract)
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
