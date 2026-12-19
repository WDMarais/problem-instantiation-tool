"""In-scope predicates (F1) for the problems in
``content.problems.cylinder_rolled_sheet``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.cylinder_rolled_sheet import cylinder_rolled_sheet
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cylinder_rolled_sheet)
def cylinder_rolled_sheet_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an x-by-h sheet (x > h) of perimeter P rolled, its h sides
    joined, into an open cylinder of height h; shown V(x), asked the x of the
    greatest volume. Worked here from the geometry, not the draw: the cylinder's
    volume from r = x/(2π) and h = P/2 − x, every stationary point of it on the
    sheet's domain (0 < x < P/2), the greatest one tested by V″ < 0. In scope when
    P is a positive whole number, the printed V is that volume, there is exactly
    one maximum, it keeps x > h, and the stored derivative and x are the ones found
    here."""
    p = instance.params
    perimeter = p["perimeter"]
    if not (isinstance(perimeter, int) and perimeter > 0):
        return [f"perimeter {perimeter!r} is not a positive whole number"]
    x = sympy.Symbol("x", positive=True)
    r, h = x / (2 * sympy.pi), sympy.Rational(perimeter, 2) - x
    volume = sympy.pi * r**2 * h
    out = []

    def in_x(expr):  # the stored expression in this x, whatever its assumptions
        return expr.subs({v: x for v in expr.free_symbols})

    shown = in_x(p["volume"])
    if sympy.simplify(shown - volume) != 0:
        out.append(f"the printed V {p['volume']} is not the cylinder's volume")
    dv = sympy.diff(volume, x)
    stationary = [t for t in sympy.solve(dv, x) if 0 < t < sympy.Rational(perimeter, 2)]
    maxima = [t for t in stationary if sympy.diff(volume, x, 2).subs(x, t) < 0]
    if len(maxima) != 1:
        return [*out, f"{len(maxima)} maxima on the sheet's domain, not one"]
    best = maxima[0]
    if not best > h.subs(x, best):
        out.append(f"at x = {best} the sheet has x ≤ h")
    if best != p["x_max"]:
        out.append(f"stored x_max {p['x_max']}, expected {best}")
    if sympy.simplify(in_x(p["derivative"]) - dv) != 0:
        out.append(f"stored derivative {p['derivative']}, expected {dv}")
    return out
