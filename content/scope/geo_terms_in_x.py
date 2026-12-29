"""In-scope predicate (F1) for ``content.problems.geo_terms_in_x``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.geo_terms_in_x import geo_terms_in_x
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(geo_terms_in_x)
def geo_terms_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three terms p·x + q of a geometric sequence. The tutee solves
    T₂² = T₁T₃. In scope when at least two terms have x, the equation has a root, its
    roots are all whole, at least one gives three terms with no 0, and none makes the
    terms equal: solved here by the quadratic formula in whole numbers."""
    (p1, p2, p3), (q1, q2, q3) = instance.params["ps"], instance.params["qs"]
    if [p1, p2, p3].count(0) > 1:
        return ["fewer than two terms with x in them"]
    a = p2 * p2 - p1 * p3
    b = 2 * p2 * q2 - p1 * q3 - p3 * q1
    c = q2 * q2 - q1 * q3
    if a == 0:
        if b == 0:
            return ["x cancels: no value of x, or every value"]
        fractions = [(-c, b)]
    else:
        square = b * b - 4 * a * c
        if square < 0:
            return ["no real x"]
        root = math.isqrt(square)
        if root * root != square:
            return ["the roots are surds"]
        fractions = [(-b + root, 2 * a), (-b - root, 2 * a)]
    if any(top % bottom for top, bottom in fractions):
        return ["a root that is not whole"]
    terms = [
        [p * (top // bottom) + q for p, q in ((p1, q1), (p2, q2), (p3, q3))]
        for top, bottom in fractions
    ]
    reasons = []
    if all(0 in t for t in terms):
        reasons.append("every root makes a term 0")
    if any(t[0] == t[1] == t[2] for t in terms):
        reasons.append("a root makes the terms equal, r = 1")
    return reasons
