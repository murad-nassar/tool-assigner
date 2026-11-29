"""Load metadata.json, the tool library (iso_tools.json) and rules_config.json.

metadata.json has a fixed structure, so only its existing fields are read.
The tool library may grow, so tool fields the rules don't use are kept in
``Tool.extra``.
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
    """Parse features. metadata.json has no units or IDs: units come from config,
    and each feature's ID is its zero-based position in the features list."""
    scale = UNIT_TO_MM[units]
    notes = [
        f"metadata.json has no units; using config units '{units}'",
        "metadata.json has no feature IDs; each ID is the feature's zero-based "
        "position in the features list",
    ]
    for note in notes:
        logger.info(note)

    features = [_parse_feature(raw, str(raw.get("type", "unknown")), fid, scale)
                for fid, raw in enumerate(data.get("features", []))]
    return Part(features=features, units="mm", notes=notes)


def _parse_feature(raw: dict[str, Any], ftype: str, fid: int, scale: float) -> Feature:
    def num(key: str) -> float:
        if key not in raw:
            raise ValueError(f"feature {fid}: metadata.json feature is missing '{key}'")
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
# Tool library (iso_tools.json)
# ----------------------------------------------------------------------

# Library length field -> Tool attribute. The flute length field depends on the type.
_LENGTH_FIELDS = {"DC": "diameter", "DCONMS": "shank_diameter", "OAL": "overall_length"}
_FLUTE_LENGTH_FIELD = {"endmill": "APMX", "drill": "LCF"}


def parse_tools(data: dict[str, Any], units: str) -> list[Tool]:
    """Parse the tool library. Its own ``units`` field wins over the config units."""
    units = data.get("units", units)
    if units not in UNIT_TO_MM:
        raise ValueError(f"tool library has unsupported units {units!r}; "
                         f"use one of {sorted(UNIT_TO_MM)}")
    scale = UNIT_TO_MM[units]
    tools: list[Tool] = []
    seen: set[str] = set()
    for n, entry in enumerate(data.get("tools", [])):
        tool = _parse_tool(entry, n, scale)
        if tool.id in seen:
            raise ValueError(f"tool library has duplicate tool id {tool.id!r}")
        seen.add(tool.id)
        tools.append(tool)
    logger.info("loaded %d tools", len(tools))
    return tools


def _parse_tool(entry: dict[str, Any], n: int, scale: float) -> Tool:
    name = entry.get("id", f"number {n}")

    def get(key: str) -> Any:
        if key not in entry:
            raise ValueError(f"tool {name}: library entry is missing '{key}'")
        return entry[key]

    tool_type = str(get("type"))
    if tool_type not in _FLUTE_LENGTH_FIELD:
        raise ValueError(f"tool {name}: unknown type {tool_type!r}; "
                         f"use one of {sorted(_FLUTE_LENGTH_FIELD)}")
    flute_key = _FLUTE_LENGTH_FIELD[tool_type]
    is_endmill = tool_type == "endmill"
    used = {"id", "type", "series", flute_key, *_LENGTH_FIELDS} | ({"ZEFP"} if is_endmill else set())

    return Tool(
        id=str(get("id")),
        type=tool_type,
        series=str(get("series")),
        **{attr: float(get(key)) * scale for key, attr in _LENGTH_FIELDS.items()},
        flute_length=float(get(flute_key)) * scale,
        flutes=int(get("ZEFP")) if is_endmill else None,
        extra={k: v for k, v in entry.items() if k not in used},
    )


def load_tools(path: str | Path, units: str) -> list[Tool]:
    return parse_tools(load_json(path), units)
