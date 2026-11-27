"""Load metadata.json, tool_config.json and rules_config.json.

metadata.json has a fixed structure, so only its existing fields are read.
The tool library may grow, so unknown tool fields are kept in ``Tool.extra``.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from .models import Feature, Hole, Part, Pocket, Rules, Slot, Tool, UnsupportedFeature

logger = logging.getLogger(__name__)

UNIT_TO_MM = {"mm": 1.0, "inch": 25.4}


def load_json(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ----------------------------------------------------------------------
# rules_config.json
# ----------------------------------------------------------------------

def parse_rules(data: dict[str, Any]) -> Rules:
    def get(path: str) -> Any:
        node: Any = data
        for key in path.split("."):
            if not isinstance(node, dict) or key not in node:
                raise ValueError(f"rules_config.json is missing '{path}'")
            node = node[key]
        return node

    units = get("units")
    if units not in UNIT_TO_MM:
        raise ValueError(f"Unsupported units {units!r}; use one of {sorted(UNIT_TO_MM)}")

    return Rules(
        units=units,
        hole_diameter_tolerance_mm=float(get("hole.diameter_tolerance_mm")),
        pocket_corner_ratio_max=float(get("pocket.corner_ratio_max")),
        pocket_stepover=float(get("pocket.stepover")),
        pocket_min_radial_passes=int(get("pocket.min_radial_passes")),
        slot_max_width_ratio=float(get("slot.max_width_ratio")),
        penalty_corner_tight=float(get("penalties.corner_tight")),
        penalty_few_radial_passes=float(get("penalties.few_radial_passes")),
        optimizer_score_tolerance=float(get("optimizer.score_tolerance")),
    )


def load_rules(path: str | Path) -> Rules:
    return parse_rules(load_json(path))


# ----------------------------------------------------------------------
# metadata.json
# ----------------------------------------------------------------------

def parse_metadata(data: dict[str, Any], units: str) -> Part:
    """Parse features. metadata.json has no units or IDs, so both come from defaults."""
    scale = UNIT_TO_MM[units]
    notes = [
        f"metadata.json has no units; using config units '{units}'",
        "metadata.json has no feature IDs; IDs are numbered per type in file order",
    ]
    for note in notes:
        logger.info(note)

    counters: dict[str, int] = {}
    features: list[Feature] = []
    for raw in data.get("features", []):
        ftype = str(raw.get("type", "unknown"))
        counters[ftype] = counters.get(ftype, 0) + 1
        fid = f"{ftype}_{counters[ftype]}"
        features.append(_parse_feature(raw, ftype, fid, scale))
    return Part(features=features, units="mm", notes=notes)


def _parse_feature(raw: dict[str, Any], ftype: str, fid: str, scale: float) -> Feature:
    def num(key: str) -> float:
        if key not in raw:
            raise ValueError(f"{fid}: metadata.json feature is missing '{key}'")
        return float(raw[key]) * scale

    center = tuple(float(v) * scale for v in raw.get("center", (0.0, 0.0, 0.0)))
    face_index = int(raw.get("face_index", -1))
    common = {"id": fid, "center": center, "face_index": face_index}

    if ftype == "hole":
        return Hole(**common, diameter=num("diameter"), depth=num("depth"),
                    through=bool(raw.get("through", False)))
    if ftype == "pocket":
        return Pocket(**common, length=num("length"), width=num("width"), depth=num("depth"),
                      corner_radius=num("corner_radius"),
                      rotation_rad=float(raw.get("rotation_rad", 0.0)))
    if ftype == "slot":
        return Slot(**common, length=num("length"), width=num("width"), depth=num("depth"),
                    rotation_rad=float(raw.get("rotation_rad", 0.0)),
                    capped=bool(raw.get("capped", False)))
    return UnsupportedFeature(**common, raw_type=ftype)


def load_metadata(path: str | Path, units: str) -> Part:
    return parse_metadata(load_json(path), units)


# ----------------------------------------------------------------------
# tool_config.json
# ----------------------------------------------------------------------

_TOOL_FIELDS = {"id", "type", "diameter"}


def parse_tools(data: dict[str, Any], units: str) -> list[Tool]:
    scale = UNIT_TO_MM[units]
    tools: list[Tool] = []
    seen: set[str] = set()
    for entry in data.get("tools", []):
        tool = Tool(
            id=str(entry["id"]),
            type=str(entry["type"]),
            diameter=float(entry["diameter"]) * scale,
            extra={k: v for k, v in entry.items() if k not in _TOOL_FIELDS},
        )
        if tool.id in seen:
            raise ValueError(f"tool_config.json has duplicate tool id {tool.id!r}")
        seen.add(tool.id)
        tools.append(tool)
    logger.info("loaded %d tools", len(tools))
    return tools


def load_tools(path: str | Path, units: str) -> list[Tool]:
    return parse_tools(load_json(path), units)
