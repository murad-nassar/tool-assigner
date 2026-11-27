"""One group of tests per rule, including tools exactly at each limit."""

from helpers import check, drill, endmill, hole, pocket, rules, slot

from tool_assigner.rules import evaluate, radial_passes

R = rules()


# ----------------------------------------------------------------------
# Pocket fit (hard)
# ----------------------------------------------------------------------

class TestPocketFit:
    def test_tool_narrower_than_pocket_passes(self):
        c = evaluate(pocket(width=20, corner_radius=5), endmill(6), R)
        assert check(c, "pocket_fit").passed

    def test_tool_wider_than_pocket_is_rejected(self):
        c = evaluate(pocket(width=9, corner_radius=10), endmill(10), R)
        assert not check(c, "pocket_fit").passed
        assert not c.feasible

    def test_tool_exactly_pocket_width_passes(self):
        c = evaluate(pocket(width=10, corner_radius=6), endmill(10), R)
        assert check(c, "pocket_fit").passed

    def test_uses_the_narrower_side(self):
        c = evaluate(pocket(width=20, length=8, corner_radius=6), endmill(10), R)
        assert not check(c, "pocket_fit").passed


# ----------------------------------------------------------------------
# Corner radius (hard limit + soft margin)
# ----------------------------------------------------------------------

class TestCornerRadius:
    def test_tool_radius_larger_than_corner_is_rejected(self):
        c = evaluate(pocket(width=30, corner_radius=2.9), endmill(6), R)
        corner = check(c, "corner_radius")
        assert corner.hard and not corner.passed
        assert not c.feasible

    def test_tool_radius_equal_to_corner_is_allowed_with_penalty_and_warning(self):
        c = evaluate(pocket(width=30, corner_radius=3.0), endmill(6), R)
        assert check(c, "corner_radius").passed
        margin = check(c, "corner_margin")
        assert not margin.passed and not margin.hard
        assert margin.penalty == R.penalty_corner_tight
        assert "equals the corner radius" in margin.message
        assert c.feasible
        assert c.penalty == R.penalty_corner_tight

    def test_tool_radius_between_90_and_100_percent_is_penalized(self):
        c = evaluate(pocket(width=30, corner_radius=3.2), endmill(6), R)  # 94%
        margin = check(c, "corner_margin")
        assert not margin.passed
        assert "equals" not in margin.message

    def test_tool_radius_exactly_at_preferred_margin_has_no_penalty(self):
        c = evaluate(pocket(width=30, corner_radius=3.0 / 0.9), endmill(6), R)  # exactly 90%
        assert check(c, "corner_margin").passed
        assert c.penalty == 0

    def test_corner_values_are_recorded(self):
        c = evaluate(pocket(width=30, corner_radius=4.0), endmill(6), R)
        assert c.values["corner_radius"] == 4.0
        assert c.values["tool_radius"] == 3.0
        assert c.values["corner_ratio"] == 0.75

    def test_tiny_corner_radius_rejects_every_end_mill(self):
        f = pocket(width=30, corner_radius=0.5)
        for d in (4, 6, 10, 16):
            assert not evaluate(f, endmill(d), R).feasible

    def test_sharp_corner_has_no_corner_check(self):
        c = evaluate(pocket(width=30, corner_radius=0.0), endmill(6), R)
        assert [ch.rule for ch in c.checks] == ["pocket_fit", "radial_passes"]
        assert c.feasible


# ----------------------------------------------------------------------
# Radial passes (soft)
# ----------------------------------------------------------------------

class TestRadialPasses:
    def test_formula_matches_overview(self):
        # ceil((9.747 - 6) / 3) + 1 = ceil(1.249) + 1 = 3
        assert radial_passes(9.747, 6, 3) == 3

    def test_exact_division_does_not_round_up(self):
        # ceil((12 - 6) / 3) + 1 = 2 + 1 = 3
        assert radial_passes(12, 6, 3) == 3

    def test_tool_as_wide_as_pocket_is_one_pass(self):
        assert radial_passes(10, 10, 5) == 1

    def test_enough_passes_has_no_penalty(self):
        c = evaluate(pocket(width=20, corner_radius=5), endmill(6), R)
        assert c.values["radial_passes"] == 6
        assert check(c, "radial_passes").passed

    def test_exactly_minimum_passes(self):
        c = evaluate(pocket(width=12, corner_radius=5), endmill(6), R)
        assert c.values["radial_passes"] == 3
        assert check(c, "radial_passes").passed

    def test_fewer_than_minimum_is_penalized_not_rejected(self):
        c = evaluate(pocket(width=12, corner_radius=6), endmill(10), R)  # 2 passes
        passes = check(c, "radial_passes")
        assert not passes.passed and not passes.hard
        assert passes.penalty == R.penalty_few_radial_passes
        assert c.feasible


# ----------------------------------------------------------------------
# Slot width (hard): no full-width slotting
# ----------------------------------------------------------------------

class TestSlotWidth:
    def test_tool_under_80_percent_passes(self):
        c = evaluate(slot(width=10), endmill(6), R)
        assert check(c, "slot_width").passed
        assert c.values["width_ratio"] == 0.6

    def test_tool_exactly_80_percent_passes(self):
        assert check(evaluate(slot(width=7.5), endmill(6), R), "slot_width").passed

    def test_tool_over_80_percent_is_rejected(self):
        c = evaluate(slot(width=10), endmill(8.5), R)
        assert not check(c, "slot_width").passed

    def test_full_width_tool_is_rejected(self):
        c = evaluate(slot(width=10), endmill(10), R)
        width = check(c, "slot_width")
        assert not width.passed
        assert "full-width slotting is not allowed" in width.message


# ----------------------------------------------------------------------
# Drill match (hard)
# ----------------------------------------------------------------------

class TestDrillMatch:
    def test_exact_match_passes(self):
        assert check(evaluate(hole(8.0), drill(8), R), "drill_match").passed

    def test_exactly_at_tolerance_passes(self):
        assert check(evaluate(hole(8.05), drill(8), R), "drill_match").passed
        assert check(evaluate(hole(7.95), drill(8), R), "drill_match").passed

    def test_outside_tolerance_is_rejected(self):
        assert not check(evaluate(hole(8.06), drill(8), R), "drill_match").passed

    def test_undersized_drill_is_rejected(self):
        # The old tool_selector.py picked DR8 here, making an 8 mm hole.
        c = evaluate(hole(9.287), drill(8), R)
        assert not c.feasible
        assert "-1.287" in check(c, "drill_match").message
