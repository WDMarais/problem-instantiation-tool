"""In-scope predicates (F1) for the problems in
``content.problems.cubic_stationary_points``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.cubic_stationary_points import cubic_stationary_points
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# ── calculus family (ladder 8) ──────────────────────────────────────────────────
#
# Of the seven calculus archetypes only the three that construct *backward toward a
# clean, well-posed answer* carry F1 surface: the cubic-turning-points ask presumes
# two distinct real stationary points, the motion ask presumes a genuine maximum
# velocity in the physical domain, and the optimisation ask presumes a genuine minimum
# for x > 0. A draw that breaks the presumption leaves a question whose own wording is
# wrong. The other four (both differentiations, the tangent line, the concavity
# read-off) are forward reports: a polynomial always has a finite derivative and a
# cubic always has exactly one real inflection, so no draw pushes them out of scope.
# (Integer turning-point/inflection coordinates are cosmetic, not scope —
# numeric_equality accepts the decimal.)
#
# Each predicate re-derives the presumption from the *presented* coefficients — f′ / f″
# solved fresh — independently of the backward construction.


@in_scope_of(cubic_stationary_points)
def cubic_stationary_points_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: cubic f(x) = a·x³ + b·x² + c·x + d, asked for *the two* turning
    points and their max/min classification. f′(x) = 3a·x² + 2b·x + c must have two
    distinct real roots — re-derive its discriminant Δ = (2b)² − 12ac from the shown
    coefficients and flag Δ ≤ 0, where the cubic has a repeated stationary point (Δ = 0,
    an inflection with a horizontal tangent) or none at all (Δ < 0) and the 'two turning
    points' ask is wrong."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    reasons: list[str] = []

    disc = (2 * b) ** 2 - 4 * (3 * a) * c
    if disc < 0:
        reasons.append(
            f"f'(x)=3·{a}x²+2·{b}x+{c} has discriminant {disc} < 0: no real "
            "stationary points, the 'two turning points' ask is unsolvable"
        )
        return reasons
    if disc == 0:
        reasons.append(
            f"f'(x) discriminant {disc} = 0: a single repeated stationary point, "
            "not the two distinct turning points the ask presumes"
        )
        return reasons

    xsym = sympy.Symbol("x")
    roots = sympy.solve(3 * a * xsym**2 + 2 * b * xsym + c, xsym)
    if frozenset(roots) != p["stationary_x"]:
        reasons.append(
            f"recovered stationary x {frozenset(roots)} disagrees with stored "
            f"{p['stationary_x']}"
        )
    return reasons
