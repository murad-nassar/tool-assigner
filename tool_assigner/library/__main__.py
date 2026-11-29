"""Command line entry point: ``python -m tool_assigner.library``."""

from __future__ import annotations

import argparse

from .build import build_library, write_library


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tool_assigner.library",
        description="Build the ISO tool library from the tables in tool_library/data.",
    )
    parser.add_argument("--data", default="tool_library/data", help="folder with the ISO CSV tables")
    parser.add_argument("--config", default="tool_library/build_config.json")
    parser.add_argument("--out", default="tool_library/iso_tools.json")
    args = parser.parse_args(argv)

    tools = build_library(args.data, args.config)
    path = write_library(tools, args.out)
    endmills = sum(t["type"] == "endmill" for t in tools)
    print(f"Wrote {len(tools)} tools ({endmills} end mills, {len(tools) - endmills} drills) to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
