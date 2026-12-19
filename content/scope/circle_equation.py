"""In-scope predicates (F1) for the problems in
``content.problems.circle_equation``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.circle_equation import circle_equation
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# ── analytic-geometry family (ladder 7) ─────────────────────────────────────────
#
# Of the eight analytic-geo archetypes five carry F1 surface. Three construct *toward a
# target answer-form*: a line equation y = m·x + c and a circle centre/radius fall out
# of scope when a draw makes that form undefined. Two more construct *backward toward an
# integer lattice answer* — the foot of a perpendicular and the circumcentre are placed
# on the integer grid by construction, but the taught method (re-solve two lines) yields
# a lattice point only for the honest draw; a construction regression that widens a
# range leaks an off-lattice or out-of-band answer, which the predicate re-solves out.
#
# The three forward read-offs (triangle five-answers, angle-between-lines, and the
# gradient+inclination of a line through two points) draw raw integer points and report
# whatever midpoint/gradient/surd/angle results — the surds and irrational-degree angles
# ARE the expected answer and every degeneracy is guarded — so they carry no F1 surface.
# (regression_line, ladder 6, is the same forward-report shape: every coefficient is a
# calculator decimal, never clamped toward round numbers, so it too carries no gate.)
#
# Each predicate re-derives the answer-form from the *presented* points/coefficients and
# flags the draw that pushes it out of scope.

_CIRCLE_RSQ_RANGE = (2, 40)  # circle_equation draws r^2 as a whole number 2..40


@in_scope_of(circle_equation)
def circle_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: x^2 + y^2 + Dx + Ey + F = 0. Completing the square gives centre
    (-D/2, -E/2) and r^2 = (D/2)^2 + (E/2)^2 - F. Re-derive both from the shown D, E, F
    and demand an integer centre (D, E even) and a positive, in-band, whole r^2 — an odd
    D/E leaks a non-integer centre and F too large leaves an imaginary circle."""
    p = instance.params
    d, e, f = p["D"], p["E"], p["F"]
    reasons: list[str] = []

    if d % 2 != 0 or e % 2 != 0:
        reasons.append(
            f"D={d}, E={e}: completing the square gives a non-integer centre"
        )
    centre_x = sympy.Rational(-d, 2)
    centre_y = sympy.Rational(-e, 2)
    rsq = sympy.Rational(d, 2) ** 2 + sympy.Rational(e, 2) ** 2 - f
    if rsq <= 0:
        reasons.append(f"radius^2 = {rsq} ≤ 0: not a real circle")
        return reasons
    lo, hi = _CIRCLE_RSQ_RANGE
    if rsq != int(rsq) or not (lo <= rsq <= hi):
        reasons.append(f"radius^2 = {rsq} outside the integer band [{lo}, {hi}]")
    if centre_x != p["centre_x"] or centre_y != p["centre_y"]:
        reasons.append(
            f"recovered centre ({centre_x}, {centre_y}) disagrees with stored "
            f"({p['centre_x']}, {p['centre_y']})"
        )
    return reasons
