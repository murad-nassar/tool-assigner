"""Part-level pass: prefer tools already used elsewhere to cut tool changes.

For each feature, in file order, the pool is the tools that passed every hard
rule and score within ``tolerance`` of the feature's best. From that pool it
picks the tool used on the most other features. Usage counts update as it goes,
so features settle on shared tools. Tools that failed a hard rule are never in
the pool.
"""

from __future__ import annotations

from collections import Counter

from .models import Assignment

EPS = 1e-9


def reduce_tool_changes(assignments: list[Assignment], tolerance: float) -> None:
    usage = Counter(a.selected.tool.id for a in assignments if a.selected)

    for a in assignments:
        best = a.selected
        if best is None or best.score is None:
            continue

        pool = [c for c in a.candidates
                if c.feasible and c.score is not None
                and c.score >= best.score - tolerance - EPS]

        def used_elsewhere(c) -> int:
            return usage[c.tool.id] - (1 if c.tool.id == best.tool.id else 0)

        # Ties on usage keep the higher score, so the best tool stays unless beaten.
        choice = max(pool, key=lambda c: (used_elsewhere(c), c.score))
        if choice is best:
            continue

        others = used_elsewhere(choice)
        usage[best.tool.id] -= 1
        usage[choice.tool.id] += 1
        a.selected = choice
        a.notes.append(
            f"part-level pass: picked {choice.tool.id} instead of {best.tool.id} "
            f"(score {choice.score:.3f} vs {best.score:.3f}, within {tolerance:.3f}); "
            f"{choice.tool.id} is already used on {others} other feature(s)"
        )
