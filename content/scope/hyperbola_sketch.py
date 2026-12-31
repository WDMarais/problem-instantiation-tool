"""In-scope predicate (F1) for ``content.problems.hyperbola_sketch``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.hyperbola_sketch import hyperbola_sketch
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(hyperbola_sketch)
def hyperbola_sketch_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a, m and q of f(x) = a/(x − m) + q, and ≥ or ≤. In scope when they are
    whole, f is a hyperbola that cuts both axes, and a sketch can show the asymptotes
    apart from the axes and the intercepts together with the bend of the curve."""
    p = instance.params
    a, m, q = p["a"], p["m"], p["q"]
    if any(v != int(v) for v in (a, m, q)):
        return ["a, m and q are not all whole"]
    reasons = []
    if a == 0:
        reasons.append("f is a straight line")
    if m == 0:
        reasons.append("f has no y-intercept")
    if q == 0:
        reasons.append("f has no x-intercept")
    if p["relation"] not in ("ge", "le"):
        reasons.append(f"no inequality {p['relation']}")
    if reasons:
        return reasons
    # The bend is √|a| from the centre along each axis. The centre is |m| and |q| from
    # the axes, the intercepts |a/q| and |a/m| from the centre; squared, times m² or q²
    size = abs(a)
    if max(m * m, q * q) > 9 * size:
        reasons.append("the bend is too small beside the asymptotes' distance")
    if size > 9 * min(m * m, q * q):
        reasons.append("an intercept is too far out")
    return reasons
