"""In-scope predicates (F1) for the problems in
``content.problems.parabola_at_hyperbola_centre``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.parabola_at_hyperbola_centre import parabola_at_hyperbola_centre
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(parabola_at_hyperbola_centre)
def parabola_at_hyperbola_centre_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: g(x) = k/(x − p) + q and a parabola f turning at P(p ; q), where
    g's asymptotes meet, with D, where they meet, printed. The tutee reads g's
    domain and f's range, two x-sets, shows f, and finds MT and the tangent at D.
    In scope when k < 0 and p, q > 0 (the figure's quadrant and branch), D lies on
    g's right branch, f through D opens down, f and g meet only at D right of the
    asymptote, D is above the x-axis, f's x-intercepts are whole with M left of
    the y-axis, and the stored answers hold — each recomputed with SymPy's solvers
    from g, P and D, checked independently of the generator."""
    g = instance.params
    x = sympy.Symbol("x")
    h, q, k, d_x, d_y = g["p"], g["q"], g["k"], g["d_x"], g["d_y"]
    if not (k < 0 and h > 0 and q > 0):
        return [f"k {k}, P({h} ; {q}) are not k < 0 with P in the first quadrant"]
    hyperbola = k / (x - h) + q
    if d_x <= h or hyperbola.subs(x, d_x) != d_y:
        return [f"D({d_x} ; {d_y}) is not on g's right branch"]
    a = sympy.Rational(d_y - q) / (d_x - h) ** 2
    f = a * (x - h) ** 2 + q
    reasons = []
    right_meets = [
        r for r in sympy.solve(sympy.Eq(f, hyperbola), x) if r.is_real and r > h
    ]
    if a >= 0 or right_meets != [d_x]:
        reasons.append(f"f = {f} does not open down meeting g's branch only at D")
    if d_y <= 0:
        reasons.append(f"D({d_x} ; {d_y}) is not above the x-axis")
    roots = sorted(sympy.solve(f, x))
    if len(roots) != 2 or not all(r.is_integer for r in roots) or roots[0] >= 0:
        return reasons + [f"f's x-intercepts {roots} are not whole with M < 0"]
    (t_x,) = sympy.solve(hyperbola, x)
    mirror = 2 * h - d_x
    gradient = sympy.diff(f, x).subs(x, d_x)
    expected = {
        "f_expr": sympy.expand(f),
        "domain_set": sympy.S.Reals - sympy.FiniteSet(h),
        "range_set": sympy.Interval(-sympy.oo, q),
        "g_below_set": sympy.Interval.Lopen(h, d_x),
        "below_d_set": sympy.solveset(f < d_y, x, sympy.S.Reals),
        "m_point": (roots[0], 0),
        "t_x": t_x,
        "mt": t_x - roots[0],
        "tangent_rhs": sympy.expand(gradient * (x - d_x) + d_y),
    }
    if expected["below_d_set"] != sympy.Union(
        sympy.Interval.open(-sympy.oo, mirror), sympy.Interval.open(d_x, sympy.oo)
    ):
        reasons.append("f < D's y is not the two rays beyond D and its mirror")
    for key, want in expected.items():
        have = g[key]
        same = (
            tuple(have) == want
            if isinstance(want, tuple)
            else sympy.simplify(sympy.sympify(have) - want) == 0
            if isinstance(want, sympy.Expr)
            else have == want
        )
        if not same:
            reasons.append(f"stored {key} {have} is not {want}")
    return reasons
