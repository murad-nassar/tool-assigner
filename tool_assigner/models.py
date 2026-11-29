"""Data classes shared by the tool assigner modules."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, ClassVar


@dataclass(frozen=True)
class Rules:
    """Thresholds and weights loaded from rules_config.json."""

    units: str
    hole_diameter_tolerance_mm: float
    pocket_corner_ratio_max: float
    pocket_stepover: float
    pocket_min_radial_passes: int
    slot_max_width_ratio: float
    penalty_corner_tight: float
    penalty_few_radial_passes: float
    optimizer_score_tolerance: float


@dataclass
class Tool:
    """One tool from the library (``tool_library/iso_tools.json``).

    The library uses ISO 13399 field names. They map to these attributes:
    DC -> ``diameter``, DCONMS -> ``shank_diameter``, OAL -> ``overall_length``,
    APMX (end mills) or LCF (drills) -> ``flute_length``, ZEFP -> ``flutes``.
    Lengths are in mm. Today's rules use only ``diameter`` (plus
    ``overall_length`` to break ties); the rest is there for future rules.
    Any other library fields are kept in ``extra`` as written.
    """

    id: str
    type: str            # "endmill" | "drill"
    series: str          # end mills: "short" | "long"; drills: "stub" | "jobber"
    diameter: float
    shank_diameter: float
    overall_length: float
    flute_length: float
    flutes: int | None = None  # end mills only
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def radius(self) -> float:
        return self.diameter / 2.0


@dataclass
class Feature:
    """Fields every feature in metadata.json has.

    ``id`` is the feature's zero-based position in metadata.json's features list.
    """

    id: int
    center: tuple[float, ...]
    face_index: int
    type: ClassVar[str] = "feature"


@dataclass
class Hole(Feature):
    diameter: float
    depth: float
    through: bool
    type: ClassVar[str] = "hole"


@dataclass
class Pocket(Feature):
    length: float
    width: float
    depth: float
    corner_radius: float
    rotation_rad: float
    type: ClassVar[str] = "pocket"

    @property
    def narrow_side(self) -> float:
        return min(self.length, self.width)


@dataclass
class Slot(Feature):
    length: float
    width: float
    depth: float
    rotation_rad: float
    capped: bool
    type: ClassVar[str] = "slot"


@dataclass
class UnsupportedFeature(Feature):
    """A feature whose type the system doesn't handle. Reported, never guessed."""

    raw_type: str
    type: ClassVar[str] = "unsupported"


@dataclass
class Part:
    features: list[Feature]
    units: str
    notes: list[str] = field(default_factory=list)


@dataclass
class Check:
    """Result of one rule for one tool on one feature.

    A failed hard check rejects the tool. A failed soft check keeps the tool
    but subtracts ``penalty`` from its score and becomes a warning.
    """

    rule: str
    passed: bool
    hard: bool
    message: str
    penalty: float = 0.0


@dataclass
class Candidate:
    tool: Tool
    checks: list[Check] = field(default_factory=list)
    values: dict[str, float] = field(default_factory=dict)
    score: float | None = None  # None when a hard rule failed

    @property
    def feasible(self) -> bool:
        return all(c.passed for c in self.checks if c.hard)

    @property
    def penalty(self) -> float:
        return sum(c.penalty for c in self.failed(hard=False))

    def failed(self, hard: bool) -> list[Check]:
        return [c for c in self.checks if not c.passed and c.hard == hard]


@dataclass
class Assignment:
    feature: Feature
    candidates: list[Candidate] = field(default_factory=list)
    selected: Candidate | None = None
    warnings: list[str] = field(default_factory=list)  # feature-level only
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        if isinstance(self.feature, UnsupportedFeature):
            return "unsupported"
        return "assigned" if self.selected else "unmachinable"
