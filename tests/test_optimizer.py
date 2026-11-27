"""Part-level pass: shared tools win close calls, hard-rule failures never do."""

from helpers import endmill, pocket, rules, slot

from tool_assigner.models import Part
from tool_assigner.scoring import assign_part


def _run(features, tools, **rule_overrides):
    assignments = assign_part(Part(features=features, units="mm"), tools, rules(**rule_overrides))
    return {a.feature.id: a for a in assignments}


def test_swaps_to_tool_used_elsewhere_when_scores_are_close():
    # slot_1: EM8 scores 1.0, EM7.8 scores 0.975 (within 0.05).
    # slot_2 and slot_3 can't take EM8, so they use EM7.8.
    tools = [endmill(8), endmill(7.8)]
    result = _run([slot(10, id="slot_1"), slot(9.75, id="slot_2"), slot(9.75, id="slot_3")], tools)
    assert {a.selected.tool.id for a in result.values()} == {"EM7.8"}
    assert any("part-level pass" in n for n in result["slot_1"].notes)


def test_keeps_best_tool_when_scores_are_not_close():
    # slot_1: EM8 scores 1.0, EM6 scores 0.75 (gap 0.25 > 0.05).
    tools = [endmill(8), endmill(6)]
    result = _run([slot(10, id="slot_1"), slot(7.5, id="slot_2"), slot(7.5, id="slot_3")], tools)
    assert result["slot_1"].selected.tool.id == "EM8"
    assert not any("part-level pass" in n for n in result["slot_1"].notes)


def test_never_swaps_in_tool_that_failed_slot_width_rule():
    # EM8 is used on three slots, and the tolerance accepts any score,
    # but EM8 fails the hard width rule on slot_4 (8 > 0.8 * 9 = 7.2).
    tools = [endmill(8), endmill(7)]
    features = [slot(10, id=f"slot_{i}") for i in (1, 2, 3)] + [slot(9, id="slot_4")]
    result = _run(features, tools, optimizer_score_tolerance=100.0)
    assert result["slot_4"].selected.tool.id == "EM7"
    em8 = next(c for c in result["slot_4"].candidates if c.tool.id == "EM8")
    assert not em8.feasible


def test_never_swaps_in_tool_that_failed_corner_radius_rule():
    # EM10 fits pockets 1-3 (corner radius 5), but its radius 5 > 4.9 on pocket_4.
    tools = [endmill(10), endmill(6)]
    features = [pocket(30, 5.0, id=f"pocket_{i}") for i in (1, 2, 3)] + [pocket(30, 4.9, id="pocket_4")]
    result = _run(features, tools, optimizer_score_tolerance=100.0)
    assert result["pocket_4"].selected.tool.id == "EM6"
    for i in (1, 2, 3):
        # With unlimited tolerance pockets 1-3 may move to EM6, but never pocket_4 to EM10.
        assert result[f"pocket_{i}"].selected.tool.id in {"EM10", "EM6"}


def test_unmachinable_features_are_left_alone():
    result = _run([slot(2, id="slot_1"), slot(10, id="slot_2")], [endmill(6)])
    assert result["slot_1"].selected is None
    assert result["slot_2"].selected.tool.id == "EM6"
