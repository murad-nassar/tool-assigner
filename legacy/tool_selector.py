"""Tool library loading and per-feature tool selection.

ToolLibrary holds the parsed tool catalog from ``config/tool_config.json``.
ToolSelector applies deterministic selection rules for each feature type,
returning the most appropriate tool ID or ``None`` with a warning logged.

Selection strategies:
    Hole   — prefer exact-match drill; fall back to nearest undersized drill;
             then to nearest undersized endmill (or nearest-any per config).
    Pocket — largest endmill whose diameter satisfies both:
             ``diameter ≤ pocket_width`` and ``diameter ≤ 2 × corner_radius``.
    Slot   — largest endmill with ``diameter ≤ slot_width``.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)

_TOLERANCE = 1e-6


@dataclass
class Tool:
    """A single cutting tool entry from the tool library.

    Required fields: ``id``, ``type``, ``diameter``.
    Any additional JSON keys are preserved in ``extra`` for forward
    compatibility (e.g. future flute_length, cost, material fields).
    """

    id: str
    type: str       # "endmill" | "drill"
    diameter: float
    extra: dict[str, Any] = field(default_factory=dict)


class ToolLibrary:
    """Parsed collection of available cutting tools.

    Args:
        tools: List of ``Tool`` instances.
    """

    def __init__(self, tools: list[Tool]) -> None:
        self._tools = tools

    def get_by_type(self, tool_type: str) -> list[Tool]:
        return [t for t in self._tools if t.type == tool_type]

    def get_drills(self) -> list[Tool]:
        return self.get_by_type("drill")

    def get_endmills(self) -> list[Tool]:
        return self.get_by_type("endmill")

    def get_by_id(self, tool_id: str) -> Tool | None:
        """Return the Tool with matching id, or None if not found."""
        return next((t for t in self._tools if t.id == tool_id), None)

    @classmethod
    def from_config(cls, config_dict: dict[str, Any]) -> ToolLibrary:
        """Parse ``{"tools": [...]}`` from tool_config.json.

        Unknown fields in each tool entry are stored in ``Tool.extra`` so
        future schema additions don't require changes here.
        """
        known = {"id", "type", "diameter"}
        tools: list[Tool] = []
        for entry in config_dict.get("tools", []):
            extra = {k: v for k, v in entry.items() if k not in known}
            tools.append(Tool(
                id=str(entry["id"]),
                type=str(entry["type"]),
                diameter=float(entry["diameter"]),
                extra=extra,
            ))
        logger.debug("ToolLibrary: loaded %d tools", len(tools))
        return cls(tools)


class ToolSelector:
    """Select the most appropriate tool for each feature.

    Selection is deterministic and reproducible: given the same tool library
    and feature parameters, the same tool is always chosen.

    Args:
        library: The available tool catalog.
        config:  The ``tool_selection`` sub-dict from ``ProcessPlanningConfig``.
    """

    def __init__(self, library: ToolLibrary, config: dict[str, Any]) -> None:
        self._library = library
        self._config = config

    def select(self, feature: dict[str, Any]) -> str | None:
        """Return the tool ID for ``feature``, or ``None`` if none fits."""
        ftype = feature["type"]
        if ftype == "hole":
            return self._select_for_hole(feature)
        if ftype == "pocket":
            return self._select_for_pocket(feature)
        if ftype == "slot":
            return self._select_for_slot(feature)
        logger.warning("Unknown feature type %r — no tool assigned", ftype)
        return None

    # ------------------------------------------------------------------
    # Private selection strategies
    # ------------------------------------------------------------------

    def _select_for_hole(self, feature: dict[str, Any]) -> str | None:
        diameter = feature["diameter"]
        prefer_drill = self._config.get("hole_prefer_drill", True)
        fallback = self._config.get("hole_fallback", "nearest_smaller")

        if prefer_drill:
            drills = self._library.get_drills()
            if drills:
                # 1. Exact match
                for t in drills:
                    if abs(t.diameter - diameter) < _TOLERANCE:
                        return t.id
                # 2. Largest undersized drill
                candidates = [t for t in drills if t.diameter <= diameter + _TOLERANCE]
                if candidates:
                    return max(candidates, key=lambda t: t.diameter).id

        # 3. Fallback strategy
        if fallback == "nearest_smaller":
            endmills = [
                t for t in self._library.get_endmills()
                if t.diameter <= diameter + _TOLERANCE
            ]
            if endmills:
                return max(endmills, key=lambda t: t.diameter).id
        elif fallback == "nearest_any":
            all_tools = self._library._tools
            if all_tools:
                return min(all_tools, key=lambda t: abs(t.diameter - diameter)).id

        logger.warning(
            "No suitable tool for hole diameter=%.3f mm (feature_id=%s)",
            diameter,
            feature.get("feature_id", "?"),
        )
        return None

    def _select_for_pocket(self, feature: dict[str, Any]) -> str | None:
        width = feature["width"]
        corner_radius = feature.get("corner_radius", float("inf"))
        # Tool must fit inside pocket width AND into the corner fillets
        max_diameter = min(width, 2.0 * corner_radius)

        candidates = [
            t for t in self._library.get_endmills()
            if t.diameter <= max_diameter + _TOLERANCE
        ]
        if candidates:
            return max(candidates, key=lambda t: t.diameter).id

        logger.warning(
            "No endmill fits pocket (width=%.3f, corner_radius=%.3f, feature_id=%s)",
            width,
            corner_radius,
            feature.get("feature_id", "?"),
        )
        return None

    def _select_for_slot(self, feature: dict[str, Any]) -> str | None:
        width = feature["width"]
        candidates = [
            t for t in self._library.get_endmills()
            if t.diameter <= width + _TOLERANCE
        ]
        if candidates:
            return max(candidates, key=lambda t: t.diameter).id

        logger.warning(
            "No endmill fits slot (width=%.3f, feature_id=%s)",
            width,
            feature.get("feature_id", "?"),
        )
        return None
