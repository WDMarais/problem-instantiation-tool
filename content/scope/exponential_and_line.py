"""In-scope predicates (F1) for the problems in
``content.problems.exponential_and_line``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.exponential_and_line import GROW_LIMIT as _EL_GROW_LIMIT
from content.problems.exponential_and_line import exponential_and_line
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(exponential_and_line)
def exponential_and_line_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f, its domain, the x of the vertical distance and the shift
    that makes g. The archetype is well-posed only when:

    - f is b^x − c with b a positive rational other than 1 and c > 1, and f has
      one real zero, whole (B), so the line through A and B is not vertical and
      g = f + c is b^x, with the log inverse;
    - the domain holds both intercepts, so A and B are on the drawn graph;
    - the distance x is a whole x in the domain other than A's and B's, where h
      and f meet;
    - b^x stays on a printable scale on the domain.
    """
    p = instance.params
    x = sympy.Symbol("x")
    f, dom, x0, shift = p["f_expr"], p["domain"], p["x0"], p["c"]
    g = sympy.simplify(f + shift)
    b = g.subs(x, 1)  # b^x at x = 1, however sympy writes (1/5)^x
    if not b.is_Rational or sympy.simplify(g - b**x) != 0:
        return [f"f + {shift} = {g} is not b^x"]
    if b <= 0 or b == 1 or shift <= 1:
        return [f"base {b} or shift {shift} gives no rising/falling f below 0 at x=0"]
    zeros = sympy.solveset(f, x, sympy.S.Reals)
    if not (isinstance(zeros, sympy.FiniteSet) and len(zeros) == 1):
        return [f"f = 0 at {zeros}, not once"]
    xb = sympy.simplify(next(iter(zeros)))  # log(8)/log(2) is 3
    reasons: list[str] = []
    if not xb.is_integer:
        reasons.append(f"B is at x = {xb}, not whole")
    if 0 not in dom or xb not in dom:
        reasons.append(f"the domain {dom} leaves out A (x = 0) or B (x = {xb})")
    if not (sympy.Integer(x0).is_integer and x0 in dom and x0 not in (0, xb)):
        reasons.append(f"the distance is asked at x = {x0}, off the domain or at A/B")
    top = max(b**dom.inf, b**dom.sup)
    if top > _EL_GROW_LIMIT:
        reasons.append(f"b^x reaches {top} on the domain, off the scale")
    return reasons
