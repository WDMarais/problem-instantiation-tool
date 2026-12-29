"""In-scope predicate (F1) for ``content.problems.geo_convergence_in_x``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.geo_convergence_in_x import geo_convergence_in_x
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(geo_convergence_in_x)
def geo_convergence_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a ± a(px + q)/s + a(px + q)²/s² ± ... The tutee finds r and solves
    −1 < r < 1. In scope when a is not 0, r has x in it, and |r| is 1 at whole values of
    x: found here where |px + q| = s."""
    p = instance.params
    if p["a"] == 0:
        return ["a first term of 0: every x converges"]
    if p["p"] == 0:
        return ["no x in the ratio"]
    ends = [Fraction(side * p["s"] - p["q"], p["p"]) for side in (-1, 1)]
    return [f"an end at x = {e}" for e in ends if e.denominator != 1]
