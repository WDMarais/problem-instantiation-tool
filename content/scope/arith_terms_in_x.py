"""In-scope predicate (F1) for ``content.problems.arith_terms_in_x``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.arith_terms_in_x import arith_terms_in_x
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(arith_terms_in_x)
def arith_terms_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three terms p·x + q of an arithmetic sequence. The tutee sets the two
    differences equal. In scope when at least two terms have x, exactly one x makes the
    differences equal, that x is whole, and the terms it gives are not all equal: read
    off the coefficients alone."""
    (p1, p2, p3), (q1, q2, q3) = instance.params["ps"], instance.params["qs"]
    if [p1, p2, p3].count(0) > 1:
        return ["fewer than two terms with x in them"]
    top, bottom = q1 - 2 * q2 + q3, 2 * p2 - p1 - p3
    if bottom == 0:
        return ["x cancels: no value of x, or every value"]
    if top % bottom:
        return [f"x = {top}/{bottom} is not whole"]
    x = top // bottom
    if p1 * x + q1 == p2 * x + q2:
        return [f"x = {x} makes the terms equal"]
    return []
