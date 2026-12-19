"""In-scope predicates (F1) for the problems in
``content.problems.hyperbola_and_line``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.hyperbola_and_line import LIMIT as _HL_LIMIT
from content.problems.hyperbola_and_line import hyperbola_and_line
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(hyperbola_and_line)
def hyperbola_and_line_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ``f`` and ``g``. Re-deriving from f alone (its intercepts solved
    afresh) and g's printed equation, the archetype is well-posed only when:

    - f has one whole x-intercept A and a whole y-intercept B, neither at O;
    - g passes through A and through B's mirror (0; −y_B), so −g is the line AB
      and f + g ≥ 0 can be read off f and −g;
    - g is not parallel to h(x) = x + p + q, and meets it at a lattice point (A
      itself is allowed: a coincidence, not an ill-posed question);
    - A, B and that point are within the printable scale;
    - k_area's two k sit d either side of A with |m|d²/2 the printed area.
    """
    p = instance.params
    f, g = p["f_expr"], p["g_expr"]
    x = sympy.Symbol("x")
    reasons: list[str] = []
    roots = sympy.solve(f, x)
    if len(roots) != 1 or not roots[0].is_integer or roots[0] == 0:
        return [f"f = {f}: x-intercepts {roots} are not one whole non-zero x"]
    xa, yb = roots[0], f.subs(x, 0)
    if not yb.is_integer or yb == 0:
        return [f"f(0) = {yb} is not a whole non-zero y"]
    if g.subs(x, xa) != 0 or g.subs(x, 0) != -yb:
        reasons.append(f"g = {g} does not pass through A({xa}; 0) and (0; {-yb})")
    m = sympy.diff(g, x)
    pole = sympy.solve(sympy.denom(sympy.together(f)), x)[0]
    t = sympy.limit(f, x, sympy.oo) - pole  # M = (pole; q) on y = x + t
    if m == 1:
        return reasons + ["g is parallel to h"]
    gh_x = sympy.solve(sympy.Eq(g, x + t), x)[0]
    if not gh_x.is_integer:
        reasons.append(f"g meets h at x = {gh_x}, not a lattice point")
    if max(abs(xa), abs(yb), abs(gh_x), abs(gh_x + t)) > _HL_LIMIT:
        reasons.append(f"A, B or g ∩ h is beyond ±{_HL_LIMIT}")
    lo, hi = sorted(p["k_set"])
    d = sympy.Rational(hi - lo, 2)
    if lo + d != xa or abs(m) * d * d / 2 != p["area"]:
        reasons.append(f"k = {lo}, {hi} do not give area {p['area']} about A")
    return reasons
