"""Run the whole pipeline on the example metadata.json and the tool library."""

import json

import pytest
from helpers import EXAMPLE_METADATA, RULES_CONFIG, TOOL_LIBRARY

from tool_assigner.__main__ import main
from tool_assigner.output import build_report, format_summary
from tool_assigner.parsing import load_metadata, load_rules, load_tools
from tool_assigner.scoring import assign_part


# Feature ID = zero-based position in metadata.json's features list.
DR9P3 = "DR-JB-D9p3"
EM1 = "EM-SQ-D1-Z2-S"
EM2_LONG = "EM-SQ-D2-Z4-L-SH6"
EM6 = "EM-SQ-D6-Z4-S"
EM8 = "EM-SQ-D8-Z4-S"

EXPECTED = {
    0: DR9P3,     # hole, 9.287: 9.3 is within +/-0.05
    1: DR9P3,     # hole, 9.292: same
    2: EM6,       # pocket, 9.747 wide: 8 mm would leave only 2 radial passes
    3: EM8,       # pocket, corner radius 4.507: 8 mm is 89% of it
    4: EM6,       # pocket, corner radius 3.923: 8 mm is too big
    5: EM6,       # pocket, corner radius 3.932: same
    6: EM8,       # slot, 10.075 wide: max 8.06
    7: EM1,       # slot, 1.681 wide: max 1.34, so only the 1 mm fits
    8: EM8,       # slot, 11.22 wide
    9: EM2_LONG,  # slot, 2.927 wide: max 2.34, and the only 2 mm tool is long
}


@pytest.fixture(scope="module")
def report():
    rules = load_rules(RULES_CONFIG)
    part = load_metadata(EXAMPLE_METADATA, rules.units)
    tools = load_tools(TOOL_LIBRARY, rules.units)
    return build_report(part, assign_part(part, tools, rules))


def _features(report):
    return {f["id"]: f for f in report["features"]}


def test_example_assignments(report):
    assert {fid: f["tool"] for fid, f in _features(report).items()} == EXPECTED


def test_example_tools_used(report):
    assert report["tools_used"] == [DR9P3, EM6, EM8, EM1, EM2_LONG]
    assert report["counts"] == {"assigned": 10, "unmachinable": 0, "unsupported": 0}


def test_short_version_wins_over_long_at_the_same_size(report):
    pocket = _features(report)[2]
    assert pocket["tool"] == EM6
    alternatives = {alt["tool"]: alt["score"] for alt in pocket["alternatives"]}
    assert alternatives["EM-SQ-D6-Z4-L"] == pocket["score"]


def test_ids_point_back_to_metadata_positions(report):
    metadata = json.loads(EXAMPLE_METADATA.read_text(encoding="utf-8"))
    assert [f["id"] for f in report["features"]] == list(range(len(metadata["features"])))
    for f in report["features"]:
        assert isinstance(f["id"], int)
        assert metadata["features"][f["id"]]["type"] == f["type"]


def test_every_feature_explains_its_result(report):
    for f in report["features"]:
        if f["tool"]:
            assert f["passed_rules"], f["id"]
        else:
            assert f["errors"], f["id"]
            assert f["rejected_tools"], f["id"]
        for rejected in f["rejected_tools"]:
            assert rejected["reasons"], (f["id"], rejected["tool"])


def test_pockets_record_corner_values(report):
    p1 = _features(report)[2]  # first pocket
    assert p1["values"]["corner_radius"] == 5.306
    assert p1["values"]["tool_radius"] == 3.0
    assert p1["values"]["radial_passes"] == 3


def test_nearest_undersized_drill_is_rejected(report):
    # The legacy code picked the largest drill below the hole; it's out of tolerance here.
    rejected = {r["tool"]: r["reasons"] for r in _features(report)[0]["rejected_tools"]}
    assert "DR-JB-D8p5" in rejected


def test_report_is_json_and_summary_lists_every_feature(report):
    json.dumps(report)
    text = format_summary(report)
    for fid in EXPECTED:
        assert f"feature {fid} (" in text


def test_cli_writes_outputs(tmp_path, capsys):
    code = main([
        "--metadata", str(EXAMPLE_METADATA),
        "--tools", str(TOOL_LIBRARY),
        "--rules", str(RULES_CONFIG),
        "--out", str(tmp_path),
        "--quiet",
    ])
    assert code == 0
    data = json.loads((tmp_path / "assignments.json").read_text(encoding="utf-8"))
    assert data["tools_used"] == [DR9P3, EM6, EM8, EM1, EM2_LONG]
    assert (tmp_path / "summary.txt").read_text(encoding="utf-8").startswith("Tool assignment summary")
    assert f"Tools used: {DR9P3}, {EM6}, {EM8}, {EM1}, {EM2_LONG}" in capsys.readouterr().out
