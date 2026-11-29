"""Small builders for features, tools and rules used across the tests.

Tests build ``Rules`` here instead of reading rules_config.json, so tuning the
config doesn't break unit tests. Only the end-to-end tests read the real files.
"""

from __future__ import annotations

from pathlib import Path

from tool_assigner.models import Hole, Pocket, Rules, Slot, Tool

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_METADATA = ROOT / "examples" / "metadata.json"
TOOL_LIBRARY = ROOT / "tool_library" / "iso_tools.json"
RULES_CONFIG = ROOT / "config" / "rules_config.json"

# How the tool library is built: md source docs, CSV copies of their tables, build config.
ENDMILLS_DOC = ROOT / "tool_library" / "endmills_iso10911.md"
DRILLS_DOC = ROOT / "tool_library" / "drills_iso235.md"
ISO_DATA = ROOT / "tool_library" / "data"
BUILD_CONFIG = ROOT / "tool_library" / "build_config.json"

DEFAULT_RULES = dict(
    units="mm",
    hole_diameter_tolerance_mm=0.05,
    pocket_corner_ratio_max=0.9,
    pocket_stepover=0.5,
    pocket_min_radial_passes=3,
    slot_max_width_ratio=0.8,
    penalty_corner_tight=0.3,
    penalty_few_radial_passes=0.5,
    optimizer_score_tolerance=0.05,
)


def rules(**overrides) -> Rules:
    return Rules(**{**DEFAULT_RULES, **overrides})


def endmill(d: float, id: str | None = None, **fields) -> Tool:
    """An end mill with placeholder lengths; pass fields to override them."""
    values = dict(series="short", shank_diameter=float(d), overall_length=60.0,
                  flute_length=20.0, flutes=4)
    return Tool(id=id or f"EM{d:g}", type="endmill", diameter=float(d), **{**values, **fields})


def drill(d: float, id: str | None = None, **fields) -> Tool:
    """A drill with placeholder lengths; pass fields to override them."""
    values = dict(series="jobber", shank_diameter=float(d), overall_length=100.0,
                  flute_length=60.0)
    return Tool(id=id or f"DR{d:g}", type="drill", diameter=float(d), **{**values, **fields})


LIBRARY = [endmill(4), endmill(6), endmill(10), endmill(16),
           drill(3), drill(5), drill(8), drill(10), drill(12)]


def pocket(width: float, corner_radius: float, length: float | None = None,
           id: int = 0) -> Pocket:
    return Pocket(id=id, center=(0.0, 0.0, 0.0), face_index=0,
                  length=length if length is not None else width * 2, width=width,
                  depth=5.0, corner_radius=corner_radius, rotation_rad=0.0)


def slot(width: float, id: int = 0) -> Slot:
    return Slot(id=id, center=(0.0, 0.0, 0.0), face_index=0, length=50.0,
                width=width, depth=5.0, rotation_rad=0.0, capped=True)


def hole(diameter: float, id: int = 0) -> Hole:
    return Hole(id=id, center=(0.0, 0.0, 0.0), face_index=0,
                diameter=diameter, depth=10.0, through=False)


def check(candidate, rule: str):
    """Return the named Check from a candidate (fails the test if missing)."""
    matches = [c for c in candidate.checks if c.rule == rule]
    assert matches, f"no {rule!r} check; got {[c.rule for c in candidate.checks]}"
    return matches[0]
