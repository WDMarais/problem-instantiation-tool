"""In-scope predicates (F1) for the problems in
``content.problems.root_formula_substitute_rearrange``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.root_formula_substitute_rearrange import (
    root_formula_substitute_rearrange,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(root_formula_substitute_rearrange)
def root_formula_substitute_rearrange_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: y = √(k u² x), with values for u and x. The tutee substitutes for
    y, then makes x the subject. In scope when the three letters are distinct, k is
    1 to 5, u's value is 2 to 12, and x's value is 2 to 400 with k·x a perfect
    square, so y comes out whole — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    if len({p["y"], p["u"], p["x"]}) != 3:
        reasons.append(f"letters {p['y']}, {p['u']}, {p['x']} are not distinct")
    k, uv, xv = p["k"], p["u_val"], p["x_val"]
    if not all(isinstance(v, int) for v in (k, uv, xv)):
        reasons.append(f"k, u, x = {k!r}, {uv!r}, {xv!r} are not all integers")
        return reasons
    if not 1 <= k <= 5:
        reasons.append(f"k = {k} outside [1, 5]")
    if not 2 <= uv <= 12:
        reasons.append(f"u = {uv} outside [2, 12]")
    if not 2 <= xv <= 400:
        reasons.append(f"x = {xv} outside [2, 400]")
    elif k > 0 and sympy.sqrt(k * xv).is_Integer is not True:
        reasons.append(f"k·x = {k * xv} is not a perfect square: y is a surd")
    return reasons
