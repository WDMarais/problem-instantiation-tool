"""In-scope predicates (F1) for the problems in
``content.problems.venn_two_set_counts``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.venn_two_set_counts import venn_two_set_counts
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(venn_two_set_counts)
def venn_two_set_counts_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: n(ℰ), the count outside A and B, n(A) and n(B). The tutee finds
    the overlap, then one set only. In scope when the printed counts are whole and
    fit one diagram: the overlap they imply, n(A) + n(B) − (n(ℰ) − outside), is
    neither negative nor more than either total, and the regions are in the draw's
    ranges (each only region 0 to 12, the overlap 0 to 10, the outside 0 to 9) —
    checked independently of the generator."""
    p = instance.params
    n, out, na, nb = p["n_total"], p["none"], p["n_a"], p["n_b"]
    reasons: list[str] = []
    if not all(isinstance(v, int) for v in (n, out, na, nb)):
        reasons.append(f"counts {n!r}, {out!r}, {na!r}, {nb!r} are not all integers")
        return reasons
    both = na + nb - (n - out)
    if not 0 <= both <= min(na, nb):
        reasons.append(f"the overlap {both} does not fit n(A) = {na}, n(B) = {nb}")
        return reasons
    for name, v, top in (
        ("A only", na - both, 12),
        ("B only", nb - both, 12),
        ("the overlap", both, 10),
        ("outside", out, 9),
    ):
        if not 0 <= v <= top:
            reasons.append(f"{name} = {v} outside [0, {top}]")
    if p["only"] not in ("a", "b"):
        reasons.append(f"only = {p['only']!r} names neither set")
    return reasons
