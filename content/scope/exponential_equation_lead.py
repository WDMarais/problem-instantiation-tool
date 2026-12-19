"""In-scope predicates (F1) for the problems in
``content.problems.exponential_equation_lead``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.exponential_equation_lead import exponential_equation_lead
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(exponential_equation_lead)
def exponential_equation_lead_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a·k^(2x) + b·k^x + c = 0 with a ≠ 1. Re-solve a·u² + b·u + c = 0
    from the shown coefficients with sympy; it must have two distinct rational
    roots (factorisable), at least one positive (else no solution), and every
    positive one an integer power of k (x = log_k u an integer, negative or
    not). Cross-check the stored candidate / valid / x-root sets."""
    p = instance.params
    k, a, b, c = p["base"], p["a_coef"], p["b_coef"], p["c_coef"]
    reasons: list[str] = []
    if a in (0, 1):
        reasons.append(f"a = {a}: not the non-monic equation this item asks")
    u = sympy.Symbol("u")
    roots = sympy.solve(a * u**2 + b * u + c, u)
    if len(set(roots)) != 2 or not all(r.is_rational for r in roots):
        reasons.append(f"a·u² + b·u + c has roots {roots}: not two distinct rationals")
        return reasons
    cands = frozenset(roots)
    valid = frozenset(r for r in cands if r > 0)
    if not valid:
        reasons.append("no candidate u is positive: k^x > 0 leaves no solution")
    x_roots = set()
    for r in valid:
        x = sympy.nsimplify(sympy.log(r, k))
        if not x.is_integer:
            reasons.append(f"u = {r} is not an integer power of {k}")
        else:
            x_roots.add(int(x))
    for key, mine in (
        ("candidate_u", cands),
        ("valid_u", valid),
        ("x_roots", frozenset(x_roots)),
    ):
        if mine != p[key]:
            reasons.append(f"stored {key} {set(p[key])} ≠ {set(mine)}")
    return reasons
