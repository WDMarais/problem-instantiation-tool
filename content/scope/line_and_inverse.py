"""In-scope predicate (F1) for ``content.problems.line_and_inverse``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.line_and_inverse import line_and_inverse
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_EDGE = 12  # how far from the origin the figure goes


@in_scope_of(line_and_inverse)
def line_and_inverse_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: g(x) = mx + c. In scope when g and its inverse are two lines that
    meet once, at a point with whole coordinates, the triangle has an area, and the
    figure holds its corners. Checked by substitution, not by the generator's steps."""
    p = instance.params
    m, c = sympy.sympify(p["m"]), sympy.sympify(p["c"])
    if m == 0:
        return ["a horizontal line has no inverse function"]
    if m == 1:
        return ["g is parallel to its inverse" if c else "g is y = x"]
    if m == -1:
        return ["g is its own inverse"]
    if c == 0:
        return ["g goes through the origin: A, B and C are one point"]
    reasons = []
    if not c.is_Integer:
        reasons.append(f"the y-intercept {c} is not whole")
    a = c / (1 - m)
    if m * a + c != a:
        reasons.append(f"({a}; {a}) is not on g")
    if not a.is_Integer:
        reasons.append(f"g meets y = x at {a}, not a whole number")
    if max(abs(a), abs(c)) > _EDGE:
        reasons.append(f"a corner is past {_EDGE}")
    return reasons
