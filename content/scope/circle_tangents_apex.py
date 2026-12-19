"""In-scope predicates (F1) for the problems in
``content.problems.circle_tangents_apex``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.circle_tangents_apex import circle_tangents_apex
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(circle_tangents_apex)
def circle_tangents_apex_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: E(p; y_E), the circle's lowest point on the vertical through its
    centre M(p; q), with AD = (q − k), and a translation along the x-axis. The
    tutee reads p, shows q by Pythagoras, writes the circle, finds the moved
    circle's gap to the y-axis, A and B, the tangent at B, C where the tangents
    meet and AĈB. In scope when exactly one root of the show-that's quadratic
    makes a real figure (q, AD and the radius positive), E is below the axis, the
    moved circle clears the y-axis, and every stored answer agrees with a refit —
    the angle by the kite MACB, 2·tan⁻¹(q/AD) — checked independently of the
    generator."""
    p = instance.params
    reasons: list[str] = []
    px, e = p["E"]
    k, shift = p["k"], p["shift"]
    if e >= 0:
        reasons.append("E is not below the x-axis")
        return reasons
    # (q − e)² = (q − k)² + q²  ⇔  q² + 2(e − k)q + (k² − e²) = 0
    b, c = 2 * (e - k), k * k - e * e
    disc = b * b - 4 * c
    if disc < 0:
        reasons.append("the show-that's quadratic has no real root")
        return reasons
    roots = {(-b + sign * math.sqrt(disc)) / 2 for sign in (1, -1)}
    fits = [q for q in roots if q > 0 and q - k > 0 and q - e > 0]
    if len(fits) != 1:
        reasons.append(f"{len(fits)} roots of the show-that make a real figure")
        return reasons
    q = fits[0]
    r, a = q - e, q - k
    xs, ys = sympy.symbols("x y")
    if sympy.expand(
        sympy.sympify(p["circle"]) - ((xs - px) ** 2 + (ys - q) ** 2 - r * r)
    ).free_symbols:
        reasons.append("the circle's equation is not the one through E about M")
    gap = abs(px + shift) - r
    if gap <= 0:
        reasons.append("the translated circle still meets the y-axis")
    m_bc = a / q
    tangent = sympy.sympify(p["tangent"])
    if (
        abs(float(tangent.diff(xs)) - m_bc) > 1e-9
        or abs(float(tangent.subs(xs, px + a))) > 1e-9
    ):
        reasons.append("the tangent is not the line through B perpendicular to MB")
    checks = {
        "p": (p["p"], px),
        "q": (p["q"], q),
        "gap": (p["gap"], gap),
        "A_x": (p["A_x"], px - a),
        "B_x": (p["B_x"], px + a),
        "m_MB": (p["m_MB"], -q / a),
        "m_BC": (p["m_BC"], m_bc),
        "C_x": (p["C_x"], px),
        "C_y": (p["C_y"], -a * a / q),
        "angle_C": (p["angle_C"], 2 * math.degrees(math.atan(q / a))),
    }
    for key, (got, want) in checks.items():
        tol = 0.02 if key == "angle_C" else 1e-9
        if abs(float(got) - want) > tol:
            reasons.append(f"{key} disagrees with the figure")
    return reasons
