"""In-scope predicates (F1) for the problems in
``content.problems.optimisation_solve``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.optimisation_solve import optimisation_solve
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(optimisation_solve)
def optimisation_solve_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: quantity Q(x) = a·x + b/x on x > 0, asked to *minimise*. Q′(x) = a −
    b/x² vanishes at x = √(b/a), and Q″ = 2b/x³ > 0 there, giving a genuine minimum,
    only when a > 0 and b > 0. Re-derive from the shown coefficients and flag a ≤ 0 (Q
    decreasing, no minimum for x > 0) or b ≤ 0 (Q′ never zero on x > 0, no stationary
    point)."""
    p = instance.params
    a, b = p["a"], p["b"]
    reasons: list[str] = []

    if a <= 0:
        reasons.append(
            f"a={a} ≤ 0: Q(x)=a·x+b/x has no minimum for x>0 (unbounded below)"
        )
        return reasons
    if b <= 0:
        reasons.append(
            f"b={b} ≤ 0: Q′(x)=a−b/x² never zero for x>0, no minimum to find"
        )
        return reasons

    x_star = sympy.sqrt(sympy.Rational(b, a))
    if x_star != p["optimal_x"]:
        reasons.append(
            f"recovered optimal x={x_star} disagrees with stored {p['optimal_x']}"
        )
    return reasons
