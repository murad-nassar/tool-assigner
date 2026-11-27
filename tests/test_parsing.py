from pathlib import Path

import pytest

from tool_assigner.models import Hole, Pocket, Slot, UnsupportedFeature
from tool_assigner.parsing import (
    load_metadata,
    load_rules,
    load_tools,
    parse_metadata,
    parse_rules,
    parse_tools,
)

ROOT = Path(__file__).resolve().parents[1]


def test_example_metadata_parses_all_features_in_order():
    part = load_metadata(ROOT / "metadata.json", "mm")
    assert [f.id for f in part.features] == [
        "hole_1", "hole_2",
        "pocket_1", "pocket_2", "pocket_3", "pocket_4",
        "slot_1", "slot_2", "slot_3", "slot_4",
    ]
    assert part.units == "mm"


def test_example_feature_fields():
    part = load_metadata(ROOT / "metadata.json", "mm")
    by_id = {f.id: f for f in part.features}

    h = by_id["hole_1"]
    assert isinstance(h, Hole)
    assert (h.diameter, h.depth, h.through) == (9.287, 15.08, False)

    p = by_id["pocket_1"]
    assert isinstance(p, Pocket)
    assert (p.length, p.width, p.depth, p.corner_radius) == (40.093, 9.747, 9.111, 5.306)
    assert p.narrow_side == 9.747

    s = by_id["slot_2"]
    assert isinstance(s, Slot)
    assert (s.width, s.capped) == (1.681, False)


def test_missing_units_and_ids_are_logged_as_notes():
    part = load_metadata(ROOT / "metadata.json", "mm")
    text = " ".join(part.notes)
    assert "no units" in text
    assert "no feature IDs" in text


def test_ids_are_numbered_per_type():
    data = {"features": [
        {"type": "slot", "center": [0, 0, 0], "face_index": 1, "length": 10,
         "width": 5, "depth": 1, "rotation_rad": 0, "capped": True},
        {"type": "hole", "center": [0, 0, 0], "face_index": 1, "diameter": 5,
         "depth": 3, "through": True},
        {"type": "slot", "center": [0, 0, 0], "face_index": 1, "length": 10,
         "width": 5, "depth": 1, "rotation_rad": 0, "capped": False},
    ]}
    assert [f.id for f in parse_metadata(data, "mm").features] == ["slot_1", "hole_1", "slot_2"]


def test_unsupported_feature_type_is_kept_not_guessed():
    data = {"features": [{"type": "chamfer", "center": [0, 0, 0], "face_index": 2}]}
    (f,) = parse_metadata(data, "mm").features
    assert isinstance(f, UnsupportedFeature)
    assert f.raw_type == "chamfer"


def test_missing_feature_field_is_reported_by_name():
    data = {"features": [{"type": "hole", "center": [0, 0, 0], "face_index": 1, "depth": 3}]}
    with pytest.raises(ValueError, match="hole_1.*diameter"):
        parse_metadata(data, "mm")


def test_inch_units_are_converted_to_mm():
    data = {"features": [{"type": "hole", "center": [1, 0, 0], "face_index": 1,
                          "diameter": 0.5, "depth": 1, "through": False}]}
    (h,) = parse_metadata(data, "inch").features
    assert h.diameter == pytest.approx(12.7)
    assert h.center[0] == pytest.approx(25.4)

    (t,) = parse_tools({"tools": [{"id": "EM", "type": "endmill", "diameter": 0.25}]}, "inch")
    assert t.diameter == pytest.approx(6.35)


def test_example_tool_library_parses():
    tools = load_tools(ROOT / "tool_config.json", "mm")
    assert len(tools) == 9
    assert [t.id for t in tools if t.type == "endmill"] == ["EM4", "EM6", "EM10", "EM16"]
    assert [t.diameter for t in tools if t.type == "drill"] == [3, 5, 8, 10, 12]


def test_extra_tool_fields_are_kept_for_future_rules():
    data = {"tools": [{"id": "EM6", "type": "endmill", "diameter": 6,
                       "flute_length": 20, "end_type": "flat"}]}
    (t,) = parse_tools(data, "mm")
    assert t.extra == {"flute_length": 20, "end_type": "flat"}


def test_duplicate_tool_ids_are_rejected():
    data = {"tools": [{"id": "EM6", "type": "endmill", "diameter": 6},
                      {"id": "EM6", "type": "endmill", "diameter": 8}]}
    with pytest.raises(ValueError, match="duplicate"):
        parse_tools(data, "mm")


def test_example_rules_config_loads():
    r = load_rules(ROOT / "rules_config.json")
    assert r.units == "mm"
    assert r.slot_max_width_ratio == 0.8
    assert r.pocket_min_radial_passes == 3


def _rules_dict():
    return {
        "units": "mm",
        "hole": {"diameter_tolerance_mm": 0.05},
        "pocket": {"corner_ratio_max": 0.9, "stepover": 0.5, "min_radial_passes": 3},
        "slot": {"max_width_ratio": 0.8},
        "penalties": {"corner_tight": 0.3, "few_radial_passes": 0.5},
        "optimizer": {"score_tolerance": 0.05},
    }


def test_missing_rule_is_reported_by_path():
    data = _rules_dict()
    del data["pocket"]["stepover"]
    with pytest.raises(ValueError, match="pocket.stepover"):
        parse_rules(data)


def test_unknown_units_are_rejected():
    data = _rules_dict()
    data["units"] = "cm"
    with pytest.raises(ValueError, match="Unsupported units"):
        parse_rules(data)
