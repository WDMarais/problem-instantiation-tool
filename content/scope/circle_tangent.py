"""In-scope predicates (F1) for the problems in
``content.problems.circle_tangent``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.circle_tangent import circle_tangent
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(circle_tangent)
def circle_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: centre C(h, k) and point P(px, py) on the circle. The tangent at P is
    y = m·x + c with m = -(px-h)/(py-k). Re-derive the radius offset from the shown
    points; flag py==k (tangent vertical, no y=mx+c) and px==h (radius gradient
    undefined — the taught method divides by px-h)."""
    p = instance.params
    h, k, px, py = p["h"], p["k"], p["px"], p["py"]
    reasons: list[str] = []

    dx, dy = px - h, py - k
    if dx == 0:
        reasons.append(
            f"P is directly above/below the centre (x={px}=h): radius gradient "
            "undefined"
        )
    if dy == 0:
        reasons.append(
            f"P is level with the centre (y={py}=k): tangent is vertical, no y=mx+c"
        )
    if reasons:
        return reasons

    tangent = -sympy.Rational(dx, dy)
    c = sympy.Rational(py) - tangent * px
    if tangent != p["tangent_gradient"]:
        reasons.append(
            f"recovered tangent gradient {tangent} disagrees with stored "
            f"{p['tangent_gradient']}"
        )
    if c != p["c"]:
        reasons.append(f"recovered intercept {c} disagrees with stored {p['c']}")
    return reasons
