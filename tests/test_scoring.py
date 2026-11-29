import pytest
from helpers import LIBRARY, drill, endmill, hole, pocket, rules, slot

from tool_assigner.models import UnsupportedFeature
from tool_assigner.scoring import assign_feature

R = rules()


def test_picks_largest_tool_that_passes_every_rule():
    a = assign_feature(pocket(width=40, corner_radius=10), LIBRARY, R)
    assert a.selected.tool.id == "EM16"
    assert a.selected.score == pytest.approx(16 / 20)


def test_penalty_lowers_score_by_its_weight():
    a = assign_feature(pocket(width=30, corner_radius=3.0), [endmill(6)], R)
    assert a.selected.score == pytest.approx(1.0 - R.penalty_corner_tight)


def test_large_enough_penalty_makes_smaller_tool_win():
    a = assign_feature(pocket(width=30, corner_radius=3.0), [endmill(4), endmill(6)],
                       rules(penalty_corner_tight=0.5))
    assert a.selected.tool.id == "EM4"
    em6 = next(c for c in a.candidates if c.tool.id == "EM6")
    assert em6.feasible  # still allowed, just ranked lower


def test_same_size_tie_goes_to_the_shorter_tool():
    # "EM6-A" sorts first by ID, so only the length decides here.
    long = endmill(6, id="EM6-A", series="long", overall_length=57.0)
    short = endmill(6, id="EM6-B", series="short", overall_length=54.0)
    a = assign_feature(pocket(width=30, corner_radius=10), [long, short], R)
    assert a.selected.tool.id == "EM6-B"
    assert a.candidates[1].score == a.selected.score


def test_sharp_corner_picks_smallest_tool_and_warns():
    a = assign_feature(pocket(width=20, corner_radius=0.0), LIBRARY, R)
    assert a.selected.tool.id == "EM4"
    assert any("sharp corners" in w for w in a.warnings)


def test_no_feasible_tool_is_unmachinable_with_reasons():
    a = assign_feature(slot(width=2.0), LIBRARY, R)
    assert a.selected is None
    assert a.status == "unmachinable"
    assert a.errors
    assert all(c.failed(hard=True) for c in a.candidates)


def test_pockets_and_slots_only_consider_end_mills():
    for f in (pocket(width=20, corner_radius=5), slot(width=10)):
        a = assign_feature(f, LIBRARY, R)
        assert {c.tool.type for c in a.candidates} == {"endmill"}


def test_holes_only_consider_drills():
    a = assign_feature(hole(8.0), LIBRARY, R)
    assert {c.tool.type for c in a.candidates} == {"drill"}
    assert a.selected.tool.id == "DR8"


def test_hole_prefers_the_closest_drill():
    a = assign_feature(hole(8.01), [drill(8.04, id="DR8.04"), drill(8)], R)
    assert a.selected.tool.id == "DR8"


def test_hole_records_tolerance_default():
    a = assign_feature(hole(8.0), LIBRARY, R)
    assert any("no hole tolerance" in n for n in a.notes)


def test_missing_tool_type_is_reported():
    a = assign_feature(hole(8.0), [endmill(6)], R)
    assert a.selected is None
    assert a.errors == ["no drills in the tool library"]


def test_unsupported_feature_is_reported():
    f = UnsupportedFeature(id=0, center=(0, 0, 0), face_index=1, raw_type="chamfer")
    a = assign_feature(f, LIBRARY, R)
    assert a.status == "unsupported"
    assert "chamfer" in a.errors[0]
