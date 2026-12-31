"""In-scope predicate (F1) for ``content.problems.log_graph_and_inverse``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.log_graph_and_inverse import log_graph_and_inverse
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_EDGE = 27  # how far along the axes the figure goes


@in_scope_of(log_graph_and_inverse)
def log_graph_and_inverse_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a point P on f(x) = log_a x, and two values f(x) is between. In scope
    when one whole a > 1 fits P, P is not the point T = (a; 1) the triangle uses, the
    figure holds P, and the two values are whole and in order."""
    p = instance.params
    x, y = (sympy.sympify(v) for v in p["P"])
    if x <= 0:
        return [f"no log of {x}"]
    if x == 1:
        return ["every base fits (1; 0)" if y == 0 else f"log 1 is not {y}"]
    if not (x.is_Integer and y.is_Integer):
        return [f"P({x}; {y}) is not at whole numbers"]
    if y <= 0:
        return [f"P({x}; {y}) gives a base under 1, or none"]
    reasons = []
    if y == 1:
        reasons.append("P is T, and its x is the base")
    if not any(a**y == x for a in range(2, int(x) + 1)):
        reasons.append(f"no whole a has a^{y} = {x}")
    if x > _EDGE:
        reasons.append(f"P is past {_EDGE}")
    lo, hi = p["between"].inf, p["between"].sup
    if not (lo.is_Integer and hi.is_Integer):
        reasons.append(f"f(x) is between {lo} and {hi}, not both whole")
    return reasons
