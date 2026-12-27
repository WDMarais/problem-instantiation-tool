"""
Steps for a line solved simultaneously with a second equation, as an op catalogue
(``OPS``) the problem models' moves name. The second is a curve y = f(x)
(``equated``) or a reciprocal equation p/x + q/y = k.

With the reciprocal equation the line is u + b·v = c, with u (one of x, y) the
letter whose coefficient is 1, so isolating it stays fraction-free. Substituting
and multiplying by xy leaves a quadratic in v; its roots, each put back into the
line, give the solution pairs (x; y). Values are exact.
"""

from __future__ import annotations

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op

X, Y = sympy.symbols("x y")


class NotRationalRootsError(ValueError):
    """The quadratic has no real roots, or roots that are not rational."""


def letters(isolate: str) -> tuple[sympy.Symbol, sympy.Symbol]:
    """(u, v): the isolated letter and the one the quadratic is in."""
    return (X, Y) if isolate == "x" else (Y, X)


def isolated(b, c, isolate: str) -> sympy.Expr:
    """u = c − b·v."""
    _, v = letters(isolate)
    return exact(c) - exact(b) * v


def equated(curve, line) -> tuple[sympy.Expr, sympy.Expr]:
    """y = curve with y replaced by the line's expression, as a memo writes it: the
    curve's side, then the line's."""
    return exact(curve), exact(line)


def cleared(p, q, k, sub, isolate: str) -> sympy.Expr:
    """p/x + q/y = k times xy is p·y + q·x = k·x·y; with u replaced by ``sub``,
    brought to one side, divided by its common factor and signed so the square
    term leads positive: the quadratic a memo writes down."""
    u, v = letters(isolate)
    side = exact(p) * Y + exact(q) * X - exact(k) * X * Y
    poly = sympy.Poly(sympy.expand(side.subs(u, sub)), v)
    _, prim = poly.primitive()
    if prim.LC() < 0:
        prim = -prim
    return prim.as_expr()


def roots(quadratic, isolate: str) -> frozenset:
    """The quadratic's rational roots in v (one, when they are equal)."""
    _, v = letters(isolate)
    found = sympy.roots(sympy.Poly(quadratic, v))
    if not found or not all(r.is_Rational for r in found):
        raise NotRationalRootsError(f"{quadratic} = 0")
    return frozenset(found)


def pairs(values, sub, isolate: str) -> frozenset:
    """Each root put back into the line: the solutions as (x, y)."""
    u, v = letters(isolate)
    out = set()
    for value in values:
        other = sympy.sympify(sub).subs(v, value)
        out.add((other, value) if u == X else (value, other))
    return frozenset(out)


def coordinates(solution_pairs) -> tuple[frozenset, frozenset]:
    """The solutions' x-values and y-values, apart: what a memo's two answer
    lines give, whichever letter the quadratic was in."""
    return (
        frozenset(x for x, _ in solution_pairs),
        frozenset(y for _, y in solution_pairs),
    )


OPS: dict[str, Op] = {
    "equated": equated,
    "isolated": lambda b, c, isolate: (isolated(b, c, isolate),),
    "cleared": lambda p, q, k, sub, isolate: (cleared(p, q, k, sub, isolate),),
    "roots": lambda quadratic, isolate: (roots(quadratic, isolate),),
    "pairs": lambda values, sub, isolate: (pairs(values, sub, isolate),),
    "coordinates": coordinates,
}
