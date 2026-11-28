"""Command line entry point: ``python -m tool_assigner``."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .output import build_report, format_summary, write_outputs
from .parsing import load_metadata, load_rules, load_tools
from .scoring import assign_part


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tool_assigner",
        description="Assign one cutting tool to each slot, pocket and hole.",
    )
    parser.add_argument("--metadata", default="examples/metadata.json")
    parser.add_argument("--tools", default="tool_library/tool_config.json")
    parser.add_argument("--rules", default="config/rules_config.json")
    parser.add_argument("--out", default="outputs", help="folder for assignments.json and summary.txt")
    parser.add_argument("--quiet", action="store_true", help="only log warnings and errors")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.WARNING if args.quiet else logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")

    rules = load_rules(args.rules)
    part = load_metadata(args.metadata, rules.units)
    tools = load_tools(args.tools, rules.units)
    report = build_report(part, assign_part(part, tools, rules))
    json_path, txt_path = write_outputs(report, Path(args.out))

    print(format_summary(report))
    print(f"Wrote {json_path} and {txt_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
