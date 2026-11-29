"""Score candidate tools and pick the best one for each feature.

score = size term - penalties of failed soft rules

Size term:
    pockets and slots: tool diameter / largest diameter the feature allows
                       (sharp-cornered pockets invert this to prefer the smallest)
    holes:             1 - |drill diameter - hole diameter| / hole diameter
"""

from __future__ import annotations

import logging

from .models import Assignment, Candidate, Feature, Hole, Part, Rules, Tool, UnsupportedFeature
from .optimizer import reduce_tool_changes
from .rules import (
    TOOL_TYPE_FOR,
    evaluate,
    feature_notes,
    feature_warnings,
    is_sharp,
    max_diameter,
)

logger = logging.getLogger(__name__)

TOOL_LABELS = {"drill": "drills", "endmill": "end mills"}


def size_score(feature: Feature, tool: Tool, rules: Rules) -> float:
    if isinstance(feature, Hole):
        return 1.0 - abs(tool.diameter - feature.diameter) / feature.diameter
    ratio = tool.diameter / max_diameter(feature, rules)
    return 1.0 - ratio if is_sharp(feature) else ratio


def score(feature: Feature, candidate: Candidate, rules: Rules) -> float | None:
    if not candidate.feasible:
        return None
    return size_score(feature, candidate.tool, rules) - candidate.penalty


def _rank(c: Candidate) -> tuple:
    # Same score and diameter (for example a short and a long version of one
    # size): prefer the shorter tool, then the ID.
    return (not c.feasible, -(c.score or 0.0), -c.tool.diameter,
            c.tool.overall_length, c.tool.id)


def assign_feature(feature: Feature, tools: list[Tool], rules: Rules) -> Assignment:
    a = Assignment(feature)
    if isinstance(feature, UnsupportedFeature):
        a.errors.append(f"unsupported feature type {feature.raw_type!r}; "
                        "only holes, pockets and slots are handled")
        logger.warning("feature %s: %s", feature.id, a.errors[-1])
        return a

    tool_type = TOOL_TYPE_FOR[feature.type]
    label = TOOL_LABELS.get(tool_type, f"{tool_type}s")
    pool = [t for t in tools if t.type == tool_type]
    a.notes.extend(feature_notes(feature, rules))
    a.warnings.extend(feature_warnings(feature))
    a.notes.append(f"considered {label} only: {', '.join(t.id for t in pool) or 'none'}")
    if not pool:
        a.errors.append(f"no {label} in the tool library")
        logger.warning("feature %s: %s", feature.id, a.errors[-1])
        return a

    for tool in pool:
        c = evaluate(feature, tool, rules)
        c.score = score(feature, c, rules)
        a.candidates.append(c)
    a.candidates.sort(key=_rank)

    best = a.candidates[0]
    if best.feasible:
        a.selected = best
    else:
        a.errors.append("no tool in the library can machine this feature; "
                        "every candidate failed a hard rule")
        logger.warning("feature %s: %s", feature.id, a.errors[-1])
    return a


def assign_part(part: Part, tools: list[Tool], rules: Rules) -> list[Assignment]:
    """Assign every feature, then run the part-level tool-change pass."""
    assignments = [assign_feature(f, tools, rules) for f in part.features]
    reduce_tool_changes(assignments, rules.optimizer_score_tolerance)
    return assignments
