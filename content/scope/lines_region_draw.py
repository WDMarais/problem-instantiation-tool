"""In-scope predicates (F1) for the problems in
``content.problems.lines_region_draw``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.lines_region_draw import lines_region_draw
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(lines_region_draw)
def lines_region_draw_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a grid from 0 to 8, the lines y = mx and x + y = c, and three
    inequalities. The tutee draws the lines and labels the region. In scope when m
    is an integer 1 to 4 and c 2 to 8 (so x + y = c meets both axes on the grid),
    the grid point printed in the memo lies on y = mx and on the grid, and some
    point of the grid satisfies all three inequalities strictly (the region has
    area) — checked on a quarter-unit mesh, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    m, c = p["m"], p["c"]
    if not all(isinstance(n, int) for n in (m, c)):
        reasons.append(f"m, c = {m!r}, {c!r} are not integers")
        return reasons
    if not 1 <= m <= 4:
        reasons.append(f"gradient {m} outside 1 to 4")
    if not 2 <= c <= 8:
        reasons.append(f"x + y = {c}: an intercept is off the 0 to 8 grid")
    k, mk = p["through"]
    if mk != m * k or not (0 < k <= 8 and 0 < mk <= 8):
        reasons.append(f"({k}, {mk}) is not a grid point of y = {m}x")

    def inside(x: sympy.Rational, y: sympy.Rational) -> bool:
        wedge = (y > 0 and y < m * x) if p["below"] else (x > 0 and y > m * x)
        band = x + y > c if p["beyond"] else x + y < c
        return wedge and band

    mesh = [sympy.Rational(i, 4) for i in range(1, 32)]
    if not any(inside(x, y) for x in mesh for y in mesh):
        reasons.append("no point of the grid satisfies all three inequalities")
    return reasons
