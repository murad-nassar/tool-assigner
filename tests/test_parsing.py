
import pytest
from helpers import EXAMPLE_METADATA, RULES_CONFIG, TOOL_LIBRARY

from tool_assigner.models import Hole, Pocket, Slot, UnsupportedFeature
from tool_assigner.parsing import (
    load_metadata,
    load_rules,
    load_tools,
    parse_metadata,
    parse_rules,
    parse_tools,
)


def test_example_metadata_parses_all_features_in_order():
    part = load_metadata(EXAMPLE_METADATA, "mm")
    assert [f.id for f in part.features] == list(range(10))
    assert [f.type for f in part.features] == ["hole"] * 2 + ["pocket"] * 4 + ["slot"] * 4
    assert part.units == "mm"


def test_example_feature_fields():
    part = load_metadata(EXAMPLE_METADATA, "mm")
    by_id = {f.id: f for f in part.features}

    h = by_id[0]  # first hole
    assert isinstance(h, Hole)
    assert (h.diameter, h.depth, h.through) == (9.287, 15.08, False)

    p = by_id[2]  # first pocket
    assert isinstance(p, Pocket)
    assert (p.length, p.width, p.depth, p.corner_radius) == (40.093, 9.747, 9.111, 5.306)
    assert p.narrow_side == 9.747

    s = by_id[7]  # second slot
    assert isinstance(s, Slot)
    assert (s.width, s.capped) == (1.681, False)


def test_missing_units_and_ids_are_logged_as_notes():
    part = load_metadata(EXAMPLE_METADATA, "mm")
    text = " ".join(part.notes)
    assert "no units" in text
    assert "no feature IDs" in text


def test_ids_are_zero_based_positions_across_all_types():
    data = {"features": [
        {"type": "slot", "center": [0, 0, 0], "face_index": 1, "length": 10,
         "width": 5, "depth": 1, "rotation_rad": 0, "capped": True},
        {"type": "hole", "center": [0, 0, 0], "face_index": 1, "diameter": 5,
         "depth": 3, "through": True},
        {"type": "slot", "center": [0, 0, 0], "face_index": 1, "length": 10,
         "width": 5, "depth": 1, "rotation_rad": 0, "capped": False},
    ]}
    assert [f.id for f in parse_metadata(data, "mm").features] == [0, 1, 2]


def test_unsupported_feature_type_is_kept_not_guessed():
    data = {"features": [{"type": "chamfer", "center": [0, 0, 0], "face_index": 2}]}
    (f,) = parse_metadata(data, "mm").features
    assert isinstance(f, UnsupportedFeature)
    assert f.raw_type == "chamfer"


def test_missing_feature_field_is_reported_by_name():
    data = {"features": [{"type": "hole", "center": [0, 0, 0], "face_index": 1, "depth": 3}]}
    with pytest.raises(ValueError, match="feature 0: .*diameter"):
        parse_metadata(data, "mm")


def test_inch_units_are_converted_to_mm():
    data = {"features": [{"type": "hole", "center": [1, 0, 0], "face_index": 1,
                          "diameter": 0.5, "depth": 1, "through": False}]}
    (h,) = parse_metadata(data, "inch").features
    assert h.diameter == pytest.approx(12.7)
    assert h.center[0] == pytest.approx(25.4)

    entry = _endmill_entry(DC=0.25, DCONMS=0.25, OAL=2, APMX=0.5)
    (t,) = parse_tools({"tools": [entry]}, "inch")
    assert (t.diameter, t.shank_diameter) == (pytest.approx(6.35), pytest.approx(6.35))
    assert (t.overall_length, t.flute_length) == (pytest.approx(50.8), pytest.approx(12.7))


def _endmill_entry(**changes):
    return {"id": "EM-SQ-D6-Z4-S", "type": "endmill", "end_type": "flat", "series": "short",
            "DC": 6.0, "DCONMS": 6.0, "OAL": 54.0, "APMX": 10.0, "RE": 0.0, "ZEFP": 4,
            "standard": "ISO 10911:2017", **changes}


def _drill_entry(**changes):
    return {"id": "DR-JB-D8p5", "type": "drill", "drill_type": "twist", "series": "jobber",
            "DC": 8.5, "DCONMS": 8.5, "OAL": 117.0, "LCF": 75.0, "SIG": 118,
            "standard": "ISO 235:2016", **changes}


def _without(entry, key):
    return {k: v for k, v in entry.items() if k != key}


def test_example_tool_library_parses():
    tools = load_tools(TOOL_LIBRARY, "mm")
    assert len(tools) == 23
    assert [t.diameter for t in tools if t.type == "endmill"] == [
        1, 2, 3, 4, 6, 6, 8, 10, 12, 16, 20]
    assert [t.diameter for t in tools if t.type == "drill"] == [
        2.5, 3.3, 4.2, 5, 6, 6.8, 8, 8.5, 9.3, 10, 10.2, 11]


def test_iso_fields_map_to_tool_attributes():
    em, dr = parse_tools({"tools": [_endmill_entry(), _drill_entry()]}, "mm")
    assert (em.type, em.series, em.diameter, em.shank_diameter) == ("endmill", "short", 6, 6)
    assert (em.overall_length, em.flute_length, em.flutes) == (54, 10, 4)  # APMX
    assert (dr.type, dr.series, dr.diameter, dr.shank_diameter) == ("drill", "jobber", 8.5, 8.5)
    assert (dr.overall_length, dr.flute_length, dr.flutes) == (117, 75, None)  # LCF


def test_other_tool_fields_are_kept_for_future_rules():
    em, dr = parse_tools({"tools": [_endmill_entry(), _drill_entry()]}, "mm")
    assert em.extra == {"end_type": "flat", "RE": 0.0, "standard": "ISO 10911:2017"}
    assert dr.extra == {"drill_type": "twist", "SIG": 118, "standard": "ISO 235:2016"}


@pytest.mark.parametrize("entry, missing", [
    (_without(_endmill_entry(), "APMX"), "APMX"),
    (_without(_endmill_entry(), "ZEFP"), "ZEFP"),
    (_without(_drill_entry(), "LCF"), "LCF"),
    (_without(_drill_entry(), "series"), "series"),
])
def test_missing_tool_field_is_reported_by_name(entry, missing):
    with pytest.raises(ValueError, match=f"tool {entry['id']}: .*'{missing}'"):
        parse_tools({"tools": [entry]}, "mm")


def test_unknown_tool_type_is_rejected():
    with pytest.raises(ValueError, match="unknown type 'reamer'"):
        parse_tools({"tools": [_drill_entry(type="reamer")]}, "mm")


def test_library_units_win_over_config_units():
    (t,) = parse_tools({"units": "mm", "tools": [_drill_entry()]}, "inch")
    assert t.diameter == 8.5
    (t,) = parse_tools({"units": "inch", "tools": [_drill_entry(DC=0.5)]}, "mm")
    assert t.diameter == 12.7


def test_duplicate_tool_ids_are_rejected():
    data = {"tools": [_endmill_entry(), _endmill_entry(DC=8.0)]}
    with pytest.raises(ValueError, match="duplicate"):
        parse_tools(data, "mm")


def test_example_rules_config_loads():
    r = load_rules(RULES_CONFIG)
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
