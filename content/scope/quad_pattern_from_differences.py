"""In-scope predicates (F1) for the problems in
``content.problems.quad_pattern_from_differences``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.quad_pattern_from_differences import quad_pattern_from_differences
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(quad_pattern_from_differences)
def quad_pattern_from_differences_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a quadratic pattern's first three first differences, a far
    term T_K and a term Tₘ. The tutee finds T_{K−1} and the general term. In
    scope when the first differences really grow by a constant non-zero amount
    (so the pattern is quadratic), the term the second part prints is not the
    first part's answer, and the printed T_K and Tₘ belong to one pattern —
    checked by walking the first differences out from Tₘ one term at a time, not
    by the formula."""
    p = instance.params
    f1, s = p["f1"], p["s_drawn"]
    big_k, m = p["K"], p["m"]
    reasons = []
    if s == 0:
        reasons.append("the first differences are constant: the pattern is linear")
        return reasons
    if big_k < 2 or m < 1:
        reasons.append(f"K = {big_k}, m = {m}: no such terms")
        return reasons
    if m in (big_k, big_k - 1):
        reasons.append(f"T_{m} is printed, but the first part asks for T_{big_k - 1}")

    def diff(j):  # T_{j+1} − T_j, the jth first difference
        out = f1
        for _ in range(j - 1):
            out += s
        return out

    t = p["T_m"]
    for j in range(m - 1, 0, -1):
        t -= diff(j)
    for j in range(1, big_k):
        t += diff(j)
    if t != p["T_K"]:
        reasons.append(
            f"T_{big_k} = {p['T_K']} printed, but walking from T_{m} gives {t}"
        )
    return reasons
