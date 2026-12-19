"""In-scope predicates (F1) for the problems in
``content.problems.algebraic_fraction_simplify``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.algebraic_fraction_simplify import algebraic_fraction_simplify
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(algebraic_fraction_simplify)
def algebraic_fraction_simplify_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (ap² + acp)/(bp² − br²). The tutee factorises top and bottom and
    cancels. In scope when a is 2 to 9 and b is 2 to 6 (a number to take out on
    each side, as in the source), r is 1 to 9 and c is r or −r, so one bracket
    cancels — checked independently of the generator."""
    a, b, r, c = (instance.params[k] for k in ("a", "b", "r", "c"))
    reasons: list[str] = []
    if not all(isinstance(v, int) for v in (a, b, r, c)):
        reasons.append(f"a, b, r, c = {a!r}, {b!r}, {r!r}, {c!r} are not all integers")
        return reasons
    if not 2 <= a <= 9:
        reasons.append(f"a = {a} outside [2, 9]")
    if not 2 <= b <= 6:
        reasons.append(f"b = {b} outside [2, 6]")
    if not 1 <= r <= 9:
        reasons.append(f"r = {r} outside [1, 9]")
    if abs(c) != r:
        reasons.append(f"c = {c} is not ±r, so no bracket cancels")
    return reasons
