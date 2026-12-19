"""In-scope predicates (F1) for the problems in
``content.problems.shrinking_circles``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.shrinking_circles import shrinking_circles
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(shrinking_circles)
def shrinking_circles_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: circle 1's radius R, each later circle through the last one's
    centre and touching it internally; asked circle k's radius, the total area of
    the first N circles and which circle has diameter D. In scope when circle k is
    past the one halving read off the stem, N needs the sum formula, and D is some
    circle's diameter, worked out by halving from R — and not circle k's, which
    the radius part would already have found."""
    p = instance.params
    big_r, k, n_circles, d = p["R"], p["k"], p["N"], sympy.Rational(p["D"])
    reasons = []
    if big_r <= 0:
        reasons.append(f"radius {big_r} is not positive")
        return reasons
    if k < 3:
        reasons.append(f"circle {k}'s radius is read off the stem")
    if n_circles < 3:
        reasons.append(f"{n_circles} areas add by hand: no series needed")
    diameter, circle = sympy.Rational(2 * big_r), 1
    while diameter > d:
        diameter /= 2
        circle += 1
    if diameter != d:
        reasons.append(f"no circle has diameter {d}")
    elif circle == k:
        reasons.append(f"diameter {d} is circle {k}'s, found in the radius part")
    elif circle < 3:
        reasons.append(f"diameter {d} is circle {circle}'s, read off the stem")
    return reasons
