"""In-scope predicates (F1) for the problems in
``content.problems.hyperbola_from_line_meetings``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.hyperbola_from_line_meetings import hyperbola_from_line_meetings
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(hyperbola_from_line_meetings)
def hyperbola_from_line_meetings_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: g(x) = x + c through the foot of f's vertical asymptote, g meeting
    y = q at x = h and f at x = x_f and on the y-axis. The tutee finds a, p, q, then
    the translation of g onto the axis of symmetry that cuts f. In scope when the
    four conditions fix one f with a ≠ 0 and p ≠ 0, f and g meet nowhere else, g is
    not already that axis (q ≠ 0) and the gradient-1 axis cuts f twice — solved
    here by sympy.solve on the conditions as printed, independently of the
    generator."""
    g = instance.params
    h, x_f = g["h"], g["x_f"]
    a, p, q, c, x = sympy.symbols("a p q c x")
    f = a / (x + p) + q
    line = x + c
    conds = [
        sympy.Eq(p, c),  # g's x-intercept −c is on x = −p
        sympy.Eq(line.subs(x, h), q),
        sympy.Eq(f.subs(x, 0), line.subs(x, 0)),
        sympy.Eq(f.subs(x, x_f), line.subs(x, x_f)),
    ]
    sols = [
        s for s in sympy.solve(conds, [a, p, q, c], dict=True)
        if s[a] != 0 and s[p] != 0
    ]  # fmt: skip
    if len(sols) != 1:
        return [f"h = {h}, x_f = {x_f} fix {len(sols)} hyperbolas, not one"]
    (s,) = sols
    reasons = []
    meet = sympy.solve(sympy.Eq(f.subs(s), line.subs(s)), x)
    if set(meet) != {0, x_f}:
        reasons.append(f"f and g meet at x = {meet}, not only 0 and {x_f}")
    if s[q] == 0:
        reasons.append("q = 0: g is already the axis of symmetry")
    cuts = sympy.solve(sympy.Eq(x + s[p] + s[q], f.subs(s)), x)
    if len([r for r in cuts if r.is_real]) != 2:
        reasons.append(f"a = {s[a]}: the gradient-1 axis does not cut f twice")
    for key in ("a", "p", "q", "c"):
        if g[key] != s[sympy.Symbol(key)]:
            reasons.append(f"stored {key} = {g[key]} ≠ {s[sympy.Symbol(key)]}")
    return reasons
