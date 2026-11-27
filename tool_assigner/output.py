"""Build the JSON report and the readable summary, with reasons for every choice."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import Assignment, Candidate, Part, UnsupportedFeature

NOT_APPLIED_NOTE = ("rules listed under Future considerations in "
                    "TOOL_ASSIGNER_OVERVIEW.md are not applied yet")


def _round(values: dict[str, float]) -> dict[str, float]:
    return {k: round(v, 4) for k, v in values.items()}


def _feature_entry(a: Assignment) -> dict[str, Any]:
    f = a.feature
    ftype = f.raw_type if isinstance(f, UnsupportedFeature) else f.type
    sel: Candidate | None = a.selected
    others = [c for c in a.candidates if c is not sel]
    return {
        "id": f.id,
        "type": ftype,
        "status": a.status,
        "tool": sel.tool.id if sel else None,
        "score": round(sel.score, 4) if sel and sel.score is not None else None,
        "values": _round(sel.values) if sel else {},
        "passed_rules": [c.message for c in sel.checks if c.passed] if sel else [],
        "warnings": a.warnings + ([c.message for c in sel.failed(hard=False)] if sel else []),
        "errors": list(a.errors),
        "notes": list(a.notes),
        "alternatives": [
            {"tool": c.tool.id, "score": round(c.score, 4),
             "warnings": [ch.message for ch in c.failed(hard=False)]}
            for c in others if c.feasible and c.score is not None
        ],
        "rejected_tools": [
            {"tool": c.tool.id, "reasons": [ch.message for ch in c.failed(hard=True)]}
            for c in others if not c.feasible
        ],
    }


def build_report(part: Part, assignments: list[Assignment]) -> dict[str, Any]:
    tools_used: list[str] = []
    for a in assignments:
        if a.selected and a.selected.tool.id not in tools_used:
            tools_used.append(a.selected.tool.id)
    statuses = [a.status for a in assignments]
    return {
        "units": part.units,
        "notes": part.notes + [NOT_APPLIED_NOTE],
        "tools_used": tools_used,
        "counts": {s: statuses.count(s) for s in ("assigned", "unmachinable", "unsupported")},
        "features": [_feature_entry(a) for a in assignments],
    }


def format_summary(report: dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        f"Tool assignment summary (units: {report['units']})",
        f"Tools used: {', '.join(report['tools_used']) or 'none'}",
        f"Features: {counts['assigned']} assigned, {counts['unmachinable']} unmachinable, "
        f"{counts['unsupported']} unsupported",
    ]
    lines += [f"Note: {n}" for n in report["notes"]]

    for f in report["features"]:
        lines.append("")
        head = f"feature {f['id']} ({f['type']})"
        if f["tool"]:
            lines.append(f"{head} -> {f['tool']}  score {f['score']:.3f}")
        else:
            lines.append(f"{head} -> {f['status'].upper()}")
        if f["values"]:
            lines.append("  values: " + ", ".join(f"{k} {v:g}" for k, v in f["values"].items()))
        lines += [f"  passed: {m}" for m in f["passed_rules"]]
        lines += [f"  warning: {m}" for m in f["warnings"]]
        lines += [f"  error: {m}" for m in f["errors"]]
        lines += [f"  note: {m}" for m in f["notes"]]
        for alt in f["alternatives"]:
            lines.append(f"  alternative: {alt['tool']} score {alt['score']:.3f}")
        for rej in f["rejected_tools"]:
            lines.append(f"  rejected {rej['tool']}: {'; '.join(rej['reasons'])}")
    return "\n".join(lines) + "\n"


def write_outputs(report: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "assignments.json"
    txt_path = out_dir / "summary.txt"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    txt_path.write_text(format_summary(report), encoding="utf-8")
    return json_path, txt_path
