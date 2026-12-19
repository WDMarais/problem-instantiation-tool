"""In-scope predicates (F1) for the problems in
``content.problems.cubic_double_root``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.cubic_double_root import cubic_double_root
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cubic_double_root)
def cubic_double_root_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: h's leading coefficient a, its x-intercepts A and C with a turning
    point at C, B its y-intercept, and a tangent's tan θ and side. The tutee writes
    h = a(x − C)²(x − A) and works from it. In scope when A and C are distinct and
    off the y-axis (else B sits on one of them), the point of inflection is whole,
    and h′(x) = tan θ has two roots of which the side keeps exactly one, a whole
    number."""
    p = instance.params
    x = sympy.Symbol("x")
    a, cx, ax = p["a"], p["c_x"], p["a_x"]
    reasons: list[str] = []
    if cx == ax:
        reasons.append("A and C coincide: the cubic has one root, not two")
        return reasons
    if 0 in (cx, ax):
        reasons.append("an x-intercept is on the y-axis, so B is A or C")
    h = a * (x - cx) ** 2 * (x - ax)
    (xi,) = sympy.solve(sympy.diff(h, x, 2), x)
    if not xi.is_integer:
        reasons.append(f"the point of inflection's x = {xi} is not whole")
    roots = sympy.solve(sympy.diff(h, x) - p["m"], x)
    if len(roots) != 2 or not all(r.is_real for r in roots):
        reasons.append(f"h'(x) = {p['m']} has roots {roots}, not two")
        return reasons
    side = p["side"]

    def on_side(r) -> bool:
        if side == "between B and C":
            return min(0, cx) < r < max(0, cx)
        return r < cx if side == "to the left of C" else r > cx

    kept = [r for r in roots if on_side(r)]
    if len(kept) != 1:
        reasons.append(f"'{side}' keeps {kept} of {roots}, not one point")
    elif not kept[0].is_integer:
        reasons.append(f"the tangent touches at x = {kept[0]}, not a whole number")
    return reasons
