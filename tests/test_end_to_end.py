"""Run the whole pipeline on the example metadata.json and tool_config.json."""

import json
from pathlib import Path

import pytest

from tool_assigner.__main__ import main
from tool_assigner.output import build_report, format_summary
from tool_assigner.parsing import load_metadata, load_rules, load_tools
from tool_assigner.scoring import assign_part

ROOT = Path(__file__).resolve().parents[1]

# Feature ID = zero-based position in metadata.json's features list.
EXPECTED = {
    0: None,      # hole, 9.287: no drill within +/-0.05
    1: None,      # hole, 9.292: no drill within +/-0.05
    2: "EM6",     # pocket
    3: "EM6",     # pocket
    4: "EM6",     # pocket
    5: "EM6",     # pocket
    6: "EM6",     # slot
    7: None,      # slot, 1.681 wide: every end mill is over 80% of the width
    8: "EM6",     # slot
    9: None,      # slot, 2.927 wide: same
}


@pytest.fixture(scope="module")
def report():
    rules = load_rules(ROOT / "rules_config.json")
    part = load_metadata(ROOT / "metadata.json", rules.units)
    tools = load_tools(ROOT / "tool_config.json", rules.units)
    return build_report(part, assign_part(part, tools, rules))


def _features(report):
    return {f["id"]: f for f in report["features"]}


def test_example_assignments(report):
    assert {fid: f["tool"] for fid, f in _features(report).items()} == EXPECTED


def test_example_uses_one_tool(report):
    assert report["tools_used"] == ["EM6"]
    assert report["counts"] == {"assigned": 6, "unmachinable": 4, "unsupported": 0}


def test_ids_point_back_to_metadata_positions(report):
    metadata = json.loads((ROOT / "metadata.json").read_text(encoding="utf-8"))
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


def test_old_undersized_drill_choice_is_rejected(report):
    rejected = {r["tool"]: r["reasons"] for r in _features(report)[0]["rejected_tools"]}
    assert "DR8" in rejected


def test_report_is_json_and_summary_lists_every_feature(report):
    json.dumps(report)
    text = format_summary(report)
    for fid in EXPECTED:
        assert f"feature {fid} (" in text


def test_cli_writes_outputs(tmp_path, capsys):
    code = main([
        "--metadata", str(ROOT / "metadata.json"),
        "--tools", str(ROOT / "tool_config.json"),
        "--rules", str(ROOT / "rules_config.json"),
        "--out", str(tmp_path),
        "--quiet",
    ])
    assert code == 0
    data = json.loads((tmp_path / "assignments.json").read_text(encoding="utf-8"))
    assert data["tools_used"] == ["EM6"]
    assert (tmp_path / "summary.txt").read_text(encoding="utf-8").startswith("Tool assignment summary")
    assert "Tools used: EM6" in capsys.readouterr().out
