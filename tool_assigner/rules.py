"""Hard (feasibility) and soft (best-practice) rules for each feature type.

Each rule adds a ``Check`` to the tool's ``Candidate``. A failed hard check
rejects the tool; a failed soft check keeps it with a penalty and a warning.
All thresholds come from ``Rules`` (rules_config.json).
"""

from __future__ import annotations

import math

from .models import Candidate, Check, Feature, Hole, Pocket, Rules, Slot, Tool

EPS = 1e-9          # float slack so values exactly at a limit pass
EQUAL_TOL = 1e-6    # tool radius counts as "equal" to the corner radius within this

TOOL_TYPE_FOR = {"hole": "drill", "pocket": "endmill", "slot": "endmill"}


def evaluate(feature: Feature, tool: Tool, rules: Rules) -> Candidate:
    if isinstance(feature, Pocket):
        return _pocket(feature, tool, rules)
    if isinstance(feature, Slot):
        return _slot(feature, tool, rules)
    if isinstance(feature, Hole):
        return _hole(feature, tool, rules)
    raise TypeError(f"no rules for feature type {feature.type!r}")


def max_diameter(feature: Pocket | Slot, rules: Rules) -> float:
    """Largest end mill diameter the feature's hard rules allow."""
    if isinstance(feature, Pocket):
        if is_sharp(feature):
            return feature.narrow_side
        return min(feature.narrow_side, 2.0 * feature.corner_radius)
    return rules.slot_max_width_ratio * feature.width


def is_sharp(feature: Feature) -> bool:
    return isinstance(feature, Pocket) and feature.corner_radius <= EPS


def feature_warnings(feature: Feature) -> list[str]:
    if is_sharp(feature):
        return ["sharp corners (radius 0) can't be made with a rotating tool; they need "
                "EDM or a design change. Picking the smallest tool that fits."]
    return []


def feature_notes(feature: Feature, rules: Rules) -> list[str]:
    if isinstance(feature, Hole):
        return [f"metadata.json has no hole tolerance; using config default "
                f"+/-{rules.hole_diameter_tolerance_mm:.3f} mm"]
    return []


def radial_passes(width: float, diameter: float, stepover: float) -> int:
    """Passes across ``width``: ceil((W - D) / stepover) + 1, at least 1."""
    if width - diameter <= EPS:
        return 1
    return math.ceil((width - diameter) / stepover - EPS) + 1


# ----------------------------------------------------------------------
# Pockets
# ----------------------------------------------------------------------

def _pocket(f: Pocket, tool: Tool, r: Rules) -> Candidate:
    c = Candidate(tool)
    d = tool.diameter
    side = f.narrow_side

    fits = d <= side + EPS
    c.checks.append(Check(
        "pocket_fit", fits, hard=True,
        message=f"diameter {d:.3f} {'<=' if fits else '>'} pocket narrower side {side:.3f}",
    ))

    _corner(c, f.corner_radius, tool, r)

    if fits:
        stepover = r.pocket_stepover * d
        passes = radial_passes(side, d, stepover)
        c.values["stepover"] = stepover
        c.values["radial_passes"] = passes
        c.checks.append(Check(
            "radial_passes", passes >= r.pocket_min_radial_passes, hard=False,
            message=(f"{passes} radial passes at {r.pocket_stepover:.0%} stepover "
                     f"(minimum {r.pocket_min_radial_passes})"),
            penalty=r.penalty_few_radial_passes,
        ))
    return c


def _corner(c: Candidate, corner_radius: float, tool: Tool, r: Rules) -> None:
    """Wall corner radius: hard limit tool R <= corner R, soft margin below that."""
    c.values["corner_radius"] = corner_radius
    c.values["tool_radius"] = tool.radius
    if corner_radius <= EPS:
        return  # sharp corner: no rotating tool can make it; warned at feature level

    ratio = tool.radius / corner_radius
    c.values["corner_ratio"] = ratio
    ok = tool.radius <= corner_radius + EPS
    c.checks.append(Check(
        "corner_radius", ok, hard=True,
        message=(f"tool radius {tool.radius:.3f} {'<=' if ok else '>'} "
                 f"corner radius {corner_radius:.3f}"),
    ))
    if not ok:
        return

    equal = abs(tool.radius - corner_radius) <= EQUAL_TOL
    detail = "equals the corner radius, so the tool wraps the corner; " if equal else ""
    c.checks.append(Check(
        "corner_margin", ratio <= r.pocket_corner_ratio_max + EPS, hard=False,
        message=(f"tool radius is {ratio:.0%} of corner radius ({detail}"
                 f"preferred <= {r.pocket_corner_ratio_max:.0%})"),
        penalty=r.penalty_corner_tight,
    ))


# ----------------------------------------------------------------------
# Slots
# ----------------------------------------------------------------------

def _slot(f: Slot, tool: Tool, r: Rules) -> Candidate:
    c = Candidate(tool)
    d = tool.diameter
    limit = r.slot_max_width_ratio * f.width
    ratio = d / f.width
    ok = d <= limit + EPS
    c.values["width_ratio"] = ratio
    c.checks.append(Check(
        "slot_width", ok, hard=True,
        message=(f"diameter {d:.3f} is {ratio:.0%} of slot width {f.width:.3f} "
                 f"(max {r.slot_max_width_ratio:.0%} = {limit:.3f})"
                 + ("" if ok else "; full-width slotting is not allowed")),
    ))
    return c


# ----------------------------------------------------------------------
# Holes
# ----------------------------------------------------------------------

def _hole(f: Hole, tool: Tool, r: Rules) -> Candidate:
    c = Candidate(tool)
    tol = r.hole_diameter_tolerance_mm
    diff = tool.diameter - f.diameter
    ok = abs(diff) <= tol + EPS
    c.values["diameter_difference"] = diff
    c.checks.append(Check(
        "drill_match", ok, hard=True,
        message=(f"drill {tool.diameter:.3f} vs hole {f.diameter:.3f}: "
                 f"off by {diff:+.3f} (tolerance +/-{tol:.3f})"),
    ))
    return c
