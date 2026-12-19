"""In-scope predicates (F1) for the problems in
``content.problems.factorise_by_grouping``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.factorise_by_grouping import factorise_by_grouping
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(factorise_by_grouping)
def factorise_by_grouping_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: px + pq + sxy + sqy. The tutee factorises it completely. In scope
    when p is 2 to 6, s and q are nonzero and at most 6 in size, and p and s share
    no factor (else the whole expression has one, and (x + q)(p + sy) is not
    complete) — checked independently of the generator."""
    p, q, s = (instance.params[k] for k in ("p", "q", "s"))
    reasons: list[str] = []
    if not all(isinstance(v, int) for v in (p, q, s)):
        reasons.append(f"p, q, s = {p!r}, {q!r}, {s!r} are not all integers")
        return reasons
    if not 2 <= p <= 6:
        reasons.append(f"p = {p} outside [2, 6]")
    for name, v in (("q", q), ("s", s)):
        if not 1 <= abs(v) <= 6:
            reasons.append(f"{name} = {v} not ±1 to ±6")
    common = [d for d in range(2, 7) if p % d == 0 and s % d == 0]
    if common:
        reasons.append(f"p = {p} and s = {s} share the factor {common[0]}")
    return reasons
