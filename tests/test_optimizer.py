"""Part-level pass: shared tools win close calls, hard-rule failures never do."""

from helpers import endmill, pocket, rules, slot

from tool_assigner.models import Part
from tool_assigner.scoring import assign_part


def _run(features, tools, **rule_overrides):
    assignments = assign_part(Part(features=features, units="mm"), tools, rules(**rule_overrides))
    return {a.feature.id: a for a in assignments}


def test_swaps_to_tool_used_elsewhere_when_scores_are_close():
    # Feature 0: EM8 scores 1.0, EM7.8 scores 0.975 (within 0.05).
    # Features 1 and 2 can't take EM8, so they use EM7.8.
    tools = [endmill(8), endmill(7.8)]
    result = _run([slot(10, id=0), slot(9.75, id=1), slot(9.75, id=2)], tools)
    assert {a.selected.tool.id for a in result.values()} == {"EM7.8"}
    assert any("part-level pass" in n for n in result[0].notes)


def test_keeps_best_tool_when_scores_are_not_close():
    # Feature 0: EM8 scores 1.0, EM6 scores 0.75 (gap 0.25 > 0.05).
    tools = [endmill(8), endmill(6)]
    result = _run([slot(10, id=0), slot(7.5, id=1), slot(7.5, id=2)], tools)
    assert result[0].selected.tool.id == "EM8"
    assert not any("part-level pass" in n for n in result[0].notes)


def test_never_swaps_in_tool_that_failed_slot_width_rule():
    # EM8 is used on three slots, and the tolerance accepts any score,
    # but EM8 fails the hard width rule on feature 3 (8 > 0.8 * 9 = 7.2).
    tools = [endmill(8), endmill(7)]
    features = [slot(10, id=i) for i in (0, 1, 2)] + [slot(9, id=3)]
    result = _run(features, tools, optimizer_score_tolerance=100.0)
    assert result[3].selected.tool.id == "EM7"
    em8 = next(c for c in result[3].candidates if c.tool.id == "EM8")
    assert not em8.feasible


def test_never_swaps_in_tool_that_failed_corner_radius_rule():
    # EM10 fits features 0-2 (corner radius 5), but its radius 5 > 4.9 on feature 3.
    tools = [endmill(10), endmill(6)]
    features = [pocket(30, 5.0, id=i) for i in (0, 1, 2)] + [pocket(30, 4.9, id=3)]
    result = _run(features, tools, optimizer_score_tolerance=100.0)
    assert result[3].selected.tool.id == "EM6"
    for i in (0, 1, 2):
        # With unlimited tolerance features 0-2 may move to EM6, but never feature 3 to EM10.
        assert result[i].selected.tool.id in {"EM10", "EM6"}


def test_unmachinable_features_are_left_alone():
    result = _run([slot(2, id=0), slot(10, id=1)], [endmill(6)])
    assert result[0].selected is None
    assert result[1].selected.tool.id == "EM6"
