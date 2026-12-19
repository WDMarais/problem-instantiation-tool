"""In-scope predicates (F1) for the problems in
``content.problems.integers_in_double_inequality``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.integers_in_double_inequality import integers_in_double_inequality
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(integers_in_double_inequality)
def integers_in_double_inequality_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: lo < n <= hi or lo <= n < hi, integer bounds. The tutee lists the
    integers between them. In scope when one end is strict and the other inclusive
    (the source's configuration), the least integer is in [-6, 2] and there are 3 to
    7 of them — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    lo, hi = p["lo"], p["hi"]
    if not (isinstance(lo, int) and isinstance(hi, int)):
        reasons.append(f"bounds {lo!r}, {hi!r} are not integers")
        return reasons
    if p["lo_strict"] == p["hi_strict"]:
        reasons.append("both ends have the same sign; the source mixes < and ≤")
    first = lo + 1 if p["lo_strict"] else lo
    last = hi - 1 if p["hi_strict"] else hi
    if not -6 <= first <= 2:
        reasons.append(f"least integer {first} outside [-6, 2]")
    if not 3 <= last - first + 1 <= 7:
        reasons.append(f"{last - first + 1} integers listed, not 3 to 7")
    return reasons
