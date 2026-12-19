"""In-scope predicates (F1) for the problems in
``content.problems.parallel_lines_circle``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.parallel_lines_circle import parallel_lines_circle
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(parallel_lines_circle)
def parallel_lines_circle_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: C(0; c) and F(0; f) on the y-axis, B the midpoint of AC, the
    equation of AE, and S. The tutee doubles B − C for A, takes LF parallel to AS
    through F, equates AE and LF for E, shows FS ⊥ AS so CF is a diameter, and
    subtracts inclinations for the angle at E. In scope when C is above the
    x-axis and F below it, A is above it and on AE, AS has a gradient, AE meets
    LF at a whole-number point strictly between G and F, and S is on AS with
    FS ⊥ AS."""
    p = instance.params
    c, f, (bx, by) = p["c"], p["f"], p["B"]
    m_ae, c_ae = sympy.Rational(p["ae_m"]), sympy.Rational(p["ae_c"])
    reasons: list[str] = []
    if not f < 0 < c:
        reasons.append(f"C(0; {c}) and F(0; {f}) are not either side of the x-axis")
    if bx == 0 or by == c:
        reasons.append(f"AS through B({bx}; {by}) and C has no slope across the axes")
        return reasons
    ax, ay = 2 * bx, 2 * by - c
    if ay <= 0:
        reasons.append(f"A({ax}; {ay}) is not above the x-axis")
    if m_ae * ax + c_ae != ay:
        reasons.append(f"A({ax}; {ay}) is not on AE")
    m = sympy.Rational(by - c, bx)
    if m_ae == m:
        reasons.append("AE is parallel to LF")
        return reasons
    ex = (f - c_ae) / (m_ae - m)
    ey = m * ex + f
    if not (ex.is_integer and ey.is_integer):
        reasons.append(f"E({ex}; {ey}) is not a whole-number point")
    if not 0 < ex / (-f / m) < 1:
        reasons.append("E is not between G and F")
    sx, sy = (sympy.Rational(v) for v in p["S"])
    if sy != m * sx + c:
        reasons.append("S is not on AS")
    elif sx == 0 or (sy - f) / sx * m != -1:
        reasons.append("FS is not perpendicular to AS")
    return reasons
