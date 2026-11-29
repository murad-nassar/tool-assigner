"""Build the ISO tool library and check it against the md source docs."""

import json
import re
import shutil
from decimal import Decimal

import pytest
from helpers import BUILD_CONFIG, DRILLS_DOC, ENDMILLS_DOC, ISO_DATA, TOOL_LIBRARY

from tool_assigner.library.__main__ import main
from tool_assigner.library.build import (
    LengthRange,
    build_catalog,
    build_drills,
    build_library,
    format_library,
    load_iso_data,
    lookup_lengths,
    parse_build_config,
    select_tools,
    validate,
)


# ----------------------------------------------------------------------
# Reading the md docs (the source of truth)
# ----------------------------------------------------------------------

def _md_table(path, heading):
    """Rows of the first table after ``heading``, as lists of cell text."""
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = []
    for line in lines[lines.index(heading) + 1:]:
        if line.startswith("|"):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
        elif rows:
            break
    return rows[2:]  # drop the header and separator rows


def _num(text):
    return None if text == "-" else float(text)


def _md_example_entry(path):
    """The example JSON entry in an md doc's "Building library entries" section."""
    match = re.search(r"```json\n(.*?)```", path.read_text(encoding="utf-8"), re.S)
    return json.loads(match.group(1))


def _md_diameters(block):
    """Diameters from an md bullet list: plain lists and 'a to b in steps of s' lines."""
    ds = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("- "):
            continue
        steps = re.fullmatch(r"- ([\d.]+) to ([\d.]+) in steps of ([\d.]+)", line)
        if steps:
            d, last, step = map(Decimal, steps.groups())
            while d <= last:
                ds.append(float(d))
                d += step
        else:
            ds.extend(float(x) for x in line[2:].split(", "))
    return ds


@pytest.fixture(scope="module")
def data():
    return load_iso_data(ISO_DATA)


@pytest.fixture(scope="module")
def tools(data):
    """The full catalog: every tool the ISO tables give."""
    return build_catalog(data, point_angle=118)


@pytest.fixture(scope="module")
def by_id(tools):
    return {t["id"]: t for t in tools}


def _config_data():
    return json.loads(BUILD_CONFIG.read_text(encoding="utf-8"))


def _config(**changes):
    """The committed build config with some values changed (``section__key=value``)."""
    cfg = _config_data()
    for path, value in changes.items():
        section, key = path.split("__")
        cfg[section][key] = value
    return parse_build_config(cfg)


# ----------------------------------------------------------------------
# CSV tables match the md docs
# ----------------------------------------------------------------------

def test_endmill_table_matches_md(data):
    md = _md_table(ENDMILLS_DOC, "### 2.1 Dimensions (Table 1)")
    assert len(data.endmill_rows) == len(md) == 22
    for row, cells in zip(data.endmill_rows, md):
        values = [_num(c) for c in cells]
        assert (row.d1, row.d2) == tuple(values[:2])
        for series, cols in (("short", values[2:5]), ("long", values[5:8])):
            expected = None if cols == [None] * 3 else tuple(cols)
            assert row.lengths[series] == expected, (row.d1, row.d2, series)


@pytest.mark.parametrize("series, heading", [
    ("stub", "### 3.2 Stub series lengths (Table 3)"),
    ("jobber", "### 3.3 Jobber series lengths (derived from Table 4)"),
])
def test_drill_length_tables_match_md(data, series, heading):
    md = [tuple(float(c) for c in cells) for cells in _md_table(DRILLS_DOC, heading)]
    assert [(r.over, r.incl, r.l1, r.l) for r in data.drill_lengths[series]] == md


def test_drill_diameters_match_md(data):
    text = DRILLS_DOC.read_text(encoding="utf-8")
    section = text.split("### 3.4 Standard diameters")[1].split("### 3.5")[0]
    stub, jobber = section.split("**Jobber")
    assert data.drill_diameters["stub"] == _md_diameters(stub)
    assert data.drill_diameters["jobber"] == _md_diameters(jobber)
    # The counts stated in the md headings.
    assert len(data.drill_diameters["stub"]) == 143
    assert len(data.drill_diameters["jobber"]) == 199


# ----------------------------------------------------------------------
# The full catalog
# ----------------------------------------------------------------------

def test_full_catalog_counts(tools):
    endmills = [t for t in tools if t["type"] == "endmill"]
    drills = [t for t in tools if t["type"] == "drill"]
    assert len(endmills) == 126
    assert sum(t["series"] == "stub" for t in drills) == 143
    assert sum(t["series"] == "jobber" for t in drills) == 199
    assert len(tools) == 468


def test_ids_are_unique(tools):
    ids = [t["id"] for t in tools]
    assert len(set(ids)) == len(ids)


@pytest.mark.parametrize("doc", [ENDMILLS_DOC, DRILLS_DOC])
def test_md_example_entries_are_built_exactly(by_id, doc):
    example = _md_example_entry(doc)
    assert by_id[example["id"]] == example


def test_only_the_blank_long_series_are_skipped(tools):
    long_d1 = {t["DC"] for t in tools if t["type"] == "endmill" and t["series"] == "long"}
    short_d1 = {t["DC"] for t in tools if t["type"] == "endmill" and t["series"] == "short"}
    assert short_d1 - long_d1 == {1.0, 1.5}


def test_flute_count_picks_the_right_flute_length_column(by_id):
    # Table 1, d1 10: long l2 is 19 for 2 or 3 flutes and 22 for 4 flutes.
    assert [by_id[f"EM-SQ-D10-Z{z}-L"]["APMX"] for z in (2, 3, 4)] == [19.0, 19.0, 22.0]
    assert [by_id[f"EM-SQ-D10-Z{z}-L"]["ZEFP"] for z in (2, 3, 4)] == [2, 3, 4]


def test_shank_suffix_only_where_two_shank_sizes_exist(tools, by_id):
    with_shank = {t["DC"] for t in tools if "-SH" in t["id"]}
    assert with_shank == {2.0, 2.5, 3.0}
    assert sum("-SH" in t["id"] for t in tools) == 36
    assert (by_id["EM-SQ-D2-Z2-S-SH3"]["DCONMS"], by_id["EM-SQ-D2-Z2-S-SH3"]["OAL"]) == (3.0, 38.0)
    assert (by_id["EM-SQ-D2-Z2-S-SH6"]["DCONMS"], by_id["EM-SQ-D2-Z2-S-SH6"]["OAL"]) == (6.0, 50.0)


def test_drill_lengths_come_from_the_diameter_range(by_id):
    # 8.5 mm is in the range over 7.50 up to 8.50.
    assert (by_id["DR-ST-D8p5"]["LCF"], by_id["DR-ST-D8p5"]["OAL"]) == (37.0, 79.0)
    assert (by_id["DR-JB-D8p5"]["LCF"], by_id["DR-JB-D8p5"]["OAL"]) == (75.0, 117.0)
    # Jobber stops at 20 mm, stub goes on to 40 mm.
    assert "DR-JB-D20" in by_id and "DR-JB-D20p5" not in by_id
    assert "DR-ST-D40" in by_id


# ----------------------------------------------------------------------
# Range lookup (over < d <= incl)
# ----------------------------------------------------------------------

def test_diameter_on_a_range_limit_takes_the_lower_range(data):
    stub = data.drill_lengths["stub"]
    assert lookup_lengths(stub, 8.5, "stub") == LengthRange(7.5, 8.5, 37.0, 79.0)
    assert lookup_lengths(stub, 8.51, "stub") == LengthRange(8.5, 9.5, 40.0, 84.0)


@pytest.mark.parametrize("d", [0.19, 40.01])
def test_diameter_outside_the_table_is_an_error(data, d):
    with pytest.raises(ValueError, match="no length range"):
        lookup_lengths(data.drill_lengths["stub"], d, "stub")


def test_overlapping_ranges_are_an_error():
    ranges = [LengthRange(1, 3, 5, 20), LengthRange(2, 4, 6, 22)]
    with pytest.raises(ValueError, match="falls in 2 length ranges"):
        lookup_lengths(ranges, 2.5, "stub")


def _copy_data(tmp_path):
    folder = tmp_path / "data"
    shutil.copytree(ISO_DATA, folder)
    return folder


def test_gap_between_ranges_is_rejected(tmp_path):
    folder = _copy_data(tmp_path)
    path = folder / "iso235_stub_lengths.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("0.24,0.30,", "0.25,0.30,"),
                    encoding="utf-8")
    with pytest.raises(ValueError, match="iso235_stub_lengths.csv line 3"):
        load_iso_data(folder)


def test_partly_filled_endmill_series_is_rejected(tmp_path):
    folder = _copy_data(tmp_path)
    path = folder / "iso10911_table1.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("1.0,3.0,38.0,3.0,3.0,,,",
                                                             "1.0,3.0,38.0,3.0,3.0,40.0,,"),
                    encoding="utf-8")
    with pytest.raises(ValueError, match="line 2: long series is only partly filled"):
        load_iso_data(folder)


# ----------------------------------------------------------------------
# Checks on the generated entries
# ----------------------------------------------------------------------

def _endmill(**changes):
    return {"id": "EM", "type": "endmill", "DC": 6.0, "DCONMS": 6.0, "OAL": 54.0,
            "APMX": 10.0, **changes}


def _drill(**changes):
    return {"id": "DR", "type": "drill", "DC": 6.0, "DCONMS": 6.0, "OAL": 93.0,
            "LCF": 57.0, **changes}


@pytest.mark.parametrize("tools, message", [
    ([_endmill(APMX=54.0)], "APMX 54.0 must be below OAL"),
    ([_endmill(DC=8.0)], "DC 8.0 is larger than DCONMS"),
    ([_drill(LCF=100.0)], "LCF 100.0 must be below OAL"),
    ([_drill(DC=0.0)], "DC must be positive"),
    ([_endmill(), _endmill()], "EM: duplicate id"),
])
def test_validate_rejects_bad_entries(tools, message):
    with pytest.raises(ValueError, match=message):
        validate(tools)


def test_validate_accepts_good_entries():
    validate([_endmill(), _drill()])


# ----------------------------------------------------------------------
# build_config.json: picking tools by ID
# ----------------------------------------------------------------------

def test_committed_config_picks_the_listed_tools(tools):
    cfg = _config_data()
    picked = select_tools(tools, parse_build_config(cfg))
    endmills, drills = cfg["endmills"]["tools"], cfg["drills"]["tools"]
    assert [t["id"] for t in picked] == endmills + drills
    assert [t["type"] for t in picked] == ["endmill"] * len(endmills) + ["drill"] * len(drills)


def test_picked_tools_are_the_catalog_entries(tools, by_id):
    for t in select_tools(tools, _config()):
        assert t == by_id[t["id"]]


def test_tools_are_kept_in_the_order_listed(tools):
    cfg = _config(endmills__tools=["EM-SQ-D10-Z4-S", "EM-SQ-D4-Z4-S"], drills__tools=[])
    assert [t["id"] for t in select_tools(tools, cfg)] == ["EM-SQ-D10-Z4-S", "EM-SQ-D4-Z4-S"]


def test_all_keeps_the_full_catalog(tools):
    cfg = _config(endmills__tools="all", drills__tools="all")
    assert select_tools(tools, cfg) == tools


def test_empty_list_keeps_no_tools_of_that_type(tools):
    picked = select_tools(tools, _config(drills__tools=[]))
    assert {t["type"] for t in picked} == {"endmill"}


@pytest.mark.parametrize("changes, message", [
    ({"endmills__tools": ["EM-SQ-D7-Z5-S"]}, "aren't endmills in the ISO tables: EM-SQ-D7-Z5-S"),
    ({"endmills__tools": ["DR-JB-D8p5"]}, "aren't endmills in the ISO tables: DR-JB-D8p5"),
    ({"drills__tools": ["DR-JB-D25"]}, "aren't drills in the ISO tables: DR-JB-D25"),
])
def test_unknown_ids_are_rejected_by_name(tools, changes, message):
    with pytest.raises(ValueError, match=message):
        select_tools(tools, _config(**changes))


def test_point_angle_comes_from_config(data):
    assert {t["SIG"] for t in build_drills(data, point_angle=135)} == {135}


@pytest.mark.parametrize("changes, message", [
    ({"endmills__tools": "some"}, "'endmills.tools' must be \"all\" or a list"),
    ({"drills__tools": [8.5]}, "'drills.tools' must be \"all\" or a list"),
    ({"drills__tools": ["DR-JB-D5", "DR-JB-D5"]}, "lists DR-JB-D5 more than once"),
    ({"drills__point_angle": 200}, "drills.point_angle"),
])
def test_bad_config_is_rejected(changes, message):
    with pytest.raises(ValueError, match=message):
        _config(**changes)


def test_missing_config_key_is_reported_by_path():
    cfg = _config_data()
    del cfg["drills"]["point_angle"]
    with pytest.raises(ValueError, match="missing 'drills.point_angle'"):
        parse_build_config(cfg)


# ----------------------------------------------------------------------
# The committed library file
# ----------------------------------------------------------------------

def test_committed_library_matches_the_generator():
    committed = json.loads(TOOL_LIBRARY.read_text(encoding="utf-8"))
    built = build_library(ISO_DATA, BUILD_CONFIG)
    assert committed == json.loads(format_library(built)), (
        "tool_library/iso_tools.json is out of date: run python -m tool_assigner.library")


def test_cli_writes_the_library(tmp_path, capsys):
    out = tmp_path / "iso_tools.json"
    code = main(["--data", str(ISO_DATA), "--config", str(BUILD_CONFIG), "--out", str(out)])
    assert code == 0
    cfg = _config_data()
    endmills, drills = len(cfg["endmills"]["tools"]), len(cfg["drills"]["tools"])
    assert len(json.loads(out.read_text(encoding="utf-8"))["tools"]) == endmills + drills
    assert (f"Wrote {endmills + drills} tools ({endmills} end mills, {drills} drills)"
            in capsys.readouterr().out)
