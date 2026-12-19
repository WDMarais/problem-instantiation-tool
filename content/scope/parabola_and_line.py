"""In-scope predicates (F1) for the problems in
``content.problems.parabola_and_line``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.parabola_and_line import LIMIT as _PL_LIMIT
from content.problems.parabola_and_line import parabola_and_line
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(parabola_and_line)
def parabola_and_line_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ``f`` expanded, and the picture's B, the root the line g passes
    through. Re-deriving from f alone (its leading coefficient and roots, solved
    afresh), the archetype is well-posed only when:

    - f has two distinct, non-zero integer roots, B among them — C is not an
      intercept and g is not the x-axis;
    - the roots are not opposites, so the turning point D is not C;
    - B's x and the roots' sum are even, so the tangent point (over B's x halved)
      and D are whole;
    - C and D are within the printable scale.
    """
    p = instance.params
    f, r = p["f_expanded"], p["r"]
    x = sympy.Symbol("x")
    reasons: list[str] = []
    roots = sympy.solve(f, x)
    if len(roots) != 2 or not all(t.is_integer for t in roots):
        return [f"f = {f}: roots {roots} are not two distinct integers"]
    if r not in roots:
        reasons.append(f"B's x = {r} is not a root of f")
    if 0 in roots:
        reasons.append("a root at 0: C is an x-intercept, g is the x-axis")
    if roots[0] + roots[1] == 0:
        reasons.append("opposite roots: D sits on C")
    if r % 2 or (roots[0] + roots[1]) % 2:
        reasons.append("B's x or the roots' sum is odd: a half-integer answer")
    cy, dy = f.subs(x, 0), f.subs(x, (roots[0] + roots[1]) / 2)
    if abs(cy) > _PL_LIMIT or abs(dy) > _PL_LIMIT:
        reasons.append(f"C's y {cy} or D's y {dy} is beyond ±{_PL_LIMIT}")
    return reasons
