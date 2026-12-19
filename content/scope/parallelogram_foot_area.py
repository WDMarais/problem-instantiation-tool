"""In-scope predicates (F1) for the problems in
``content.problems.parallelogram_foot_area``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
from fractions import Fraction

import sympy

from content.problems.parallelogram_foot_area import parallelogram_foot_area
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(parallelogram_foot_area)
def parallelogram_foot_area_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the vertices of a triangle PQR. The tutee finds QR (a surd), its
    gradient, inclination and equation, the S that makes PQRS a parallelogram, the
    foot T of the perpendicular from P to QR, and PQRS's area. In scope when QR
    has a gradient, an inclination and a perpendicular gradient (neither vertical
    nor horizontal), QR is a surd and not whole, P is off the line, the foot lies
    strictly inside the segment QR (T is a point on it), and every stored answer
    agrees with a refit by vectors — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    (px, py), (qx, qy), (rx, ry) = p["P"], p["Q"], p["R"]
    dx, dy = rx - qx, ry - qy
    if dx == 0 or dy == 0:
        reasons.append("QR is vertical or horizontal")
        return reasons
    cross = dx * (py - qy) - dy * (px - qx)
    if cross == 0:
        reasons.append("P lies on QR: there is no triangle")
        return reasons
    d2 = dx * dx + dy * dy
    if math.isqrt(d2) ** 2 == d2:
        reasons.append("QR is whole, not a surd")
    lam = Fraction(dx * (px - qx) + dy * (py - qy), d2)
    if not 0 < lam < 1:
        reasons.append("the foot of the perpendicular is not between Q and R")
    tx, ty = qx + lam * dx, qy + lam * dy
    m = Fraction(dy, dx)
    c = qy - m * qx
    theta = math.degrees(math.atan2(dy, dx)) % 180
    xs = sympy.Symbol("x")
    checks = {
        "QR": (float(p["QR"]), math.sqrt(d2)),
        "m_QR": (float(p["m_QR"]), float(m)),
        "theta": (float(p["theta"]), theta),
        "S_x": (float(p["S_x"]), px + dx),
        "S_y": (float(p["S_y"]), py + dy),
        "m_PT": (float(p["m_PT"]), -dx / dy),
        "T_x": (float(p["T_x"]), float(tx)),
        "T_y": (float(p["T_y"]), float(ty)),
        "PT": (float(p["PT"]), abs(cross) / math.sqrt(d2)),
        "area": (float(p["area"]), abs(cross)),
    }
    for key, (got, want) in checks.items():
        tol = 0.006 if key == "theta" else 1e-9
        if abs(got - want) > tol:
            reasons.append(f"{key} disagrees with the vertices")
    for key, (slope, (x0, y0)) in {
        "line_QR": (m, (qx, qy)),
        "line_PT": (Fraction(-dx, dy), (px, py)),
    }.items():
        line = sympy.sympify(p[key])
        if line.diff(xs) != sympy.Rational(slope.numerator, slope.denominator) or (
            line.subs(xs, x0) != y0
        ):
            reasons.append(f"{key} is not the line its part asks for")
    if float(c) != float(p["c_QR"]):
        reasons.append("c_QR disagrees with the vertices")
    return reasons
