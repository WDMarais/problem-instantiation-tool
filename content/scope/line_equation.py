"""In-scope predicates (F1) for the problems in
``content.problems.line_equation``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.line_equation import line_equation
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(line_equation)
def line_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: line L through two points, a point P, and 'parallel'/'perpendicular'.
    The required line is y = m·x + c. Re-derive m from the shown points and the
    relation; flag the draws where that gradient is undefined — a vertical L (no m),
    or a horizontal L asked for a perpendicular (the required line is vertical)."""
    p = instance.params
    gx1, gy1, gx2, gy2 = p["gx1"], p["gy1"], p["gx2"], p["gy2"]
    px, py = p["px"], p["py"]
    relation = p["relation"]
    reasons: list[str] = []

    if gx1 == gx2:
        reasons.append(
            f"line L is vertical (x={gx1} twice): gradient undefined, no y=mx+c"
        )
        return reasons
    if relation == "perpendicular" and gy1 == gy2:
        reasons.append(
            f"L is horizontal (y={gy1} twice) and the ask is perpendicular: "
            "the required line is vertical, no y=mx+c"
        )
        return reasons

    m_l = sympy.Rational(gy2 - gy1, gx2 - gx1)
    required = m_l if relation == "parallel" else -1 / m_l
    c = sympy.Rational(py) - required * px
    if required != p["required_gradient"]:
        reasons.append(
            f"recovered gradient {required} disagrees with stored "
            f"{p['required_gradient']}"
        )
    if c != p["c"]:
        reasons.append(f"recovered intercept {c} disagrees with stored {p['c']}")
    return reasons
