"""
Steps for a line solved simultaneously with a second equation, as an op catalogue
(``OPS``) the problem models' moves name. The second is a curve y = f(x)
(``equated``), a second-degree equation Ax² + Bxy + Cy² = D (``made_subject``,
``put_in``), a reciprocal equation p/x + q/y = k, or an equation in x and y with both
letters on both sides, the two stated in words (``more_or_less``, ``put_in_sides``).

With the reciprocal equation the line is u + b·v = c, with u (one of x, y) the
letter whose coefficient is 1, so isolating it stays fraction-free. Substituting
and multiplying by xy leaves a quadratic in v; its roots, each put back into the
line, give the solution pairs (x; y). Values are exact.
"""

from __future__ import annotations

import sympy

from content.steps import quadratics
from content.steps.exact import exact
from problem_instantiation_tool.model import Op

X, Y = sympy.symbols("x y")


MORE, LESS, EQUAL = "more", "less", "equal"  # how a sentence compares two amounts


class UnknownComparisonError(ValueError):
    """``more_or_less`` was given a word it has no sign for."""


class NotRationalRootsError(ValueError):
    """The quadratic has no real roots, or roots that are not rational."""


def letters(isolate: str) -> tuple[sympy.Symbol, sympy.Symbol]:
    """(u, v): the isolated letter and the one the quadratic is in."""
    return (X, Y) if isolate == "x" else (Y, X)


def isolated(b, c, isolate: str) -> sympy.Expr:
    """u = c − b·v."""
    _, v = letters(isolate)
    return exact(c) - exact(b) * v


def made_subject(a, b, c, isolate: str) -> sympy.Expr:
    """What the isolated letter equals, from the line ax + by = c."""
    of_x, of_y, c = exact(a), exact(b), exact(c)
    if isolate == "x":
        return sympy.expand((c - of_y * Y) / of_x)
    return sympy.expand((c - of_x * X) / of_y)


def put_in(expression, sub, isolate: str) -> sympy.Expr:
    """An expression in x and y with u replaced by ``sub``, the brackets left as they
    are: x² + xy with y = 3 - 2x gives x² + x(3 - 2x)."""
    u, _ = letters(isolate)
    return exact(expression).subs(u, exact(sub))


def more_or_less(than, amount, how: str) -> sympy.Expr:
    """What "``amount`` more (less) than ``than``" is, as an expression."""
    if how not in (MORE, LESS, EQUAL):
        raise UnknownComparisonError(f"{how!r}")
    if how == EQUAL:
        return exact(than)
    return exact(than) + (exact(amount) if how == MORE else -exact(amount))


def put_in_sides(left, right, sub, isolate: str) -> tuple[sympy.Expr, sympy.Expr]:
    """Both sides of an equation in x and y with u replaced by ``sub``, the brackets
    left as they are: 5xy = x² + 6 with x = y + 2 gives 5y(y + 2) and (y + 2)² + 6."""
    return put_in(left, sub, isolate), put_in(right, sub, isolate)


def equated(curve, line) -> tuple[sympy.Expr, sympy.Expr]:
    """y = curve with y replaced by the line's expression, as a memo writes it: the
    curve's side, then the line's."""
    return exact(curve), exact(line)


def substituted(p, q, sub, isolate: str) -> sympy.Expr:
    """p/x + q/y with u replaced by ``sub``: the reciprocal equation's left side, in
    v alone."""
    u, _ = letters(isolate)
    return (exact(p) / X + exact(q) / Y).subs(u, exact(sub))


def cleared(in_one_letter, k, sub, isolate: str) -> tuple[sympy.Expr, sympy.Expr]:
    """Both sides times xy (v and what replaced u), the brackets left as they are:
    2/(2 - y) + 3/y = k gives 2y + 3(2 - y) and k*y*(2 - y)."""
    _, v = letters(isolate)
    sub = exact(sub)
    terms = [_times_xy(t, v, sub) for t in sympy.Add.make_args(exact(in_one_letter))]
    # unevaluated: SymPy would add 2y + (-2y - 9) up, which is the next step
    return sympy.Add(*terms, evaluate=False), exact(k) * v * sub


def _times_xy(term, v, sub) -> sympy.Expr:
    """One fraction times v and ``sub``: the one it is over cancels, the other stays
    as it is written. ``cancel`` rather than a product, since SymPy may have moved a
    minus sign out of the denominator."""
    for over, other in ((v, sub), (sub, v)):
        top = sympy.cancel(term * over)
        if sympy.fraction(top)[1].is_number:
            # unevaluated: SymPy would multiply a number into a lone bracket
            return other if top == 1 else sympy.Mul(top, other, evaluate=False)
    return sympy.cancel(term * v * sub)


def expanded(left, right, isolate: str) -> tuple[tuple, tuple]:
    """Each side multiplied out and like terms added, as its coefficients (of v², of
    v, constant). Not as an expression: that would equal the side it came from, so
    a check could not tell it from the brackets copied out."""
    _, v = letters(isolate)
    return _coefficients(left, v), _coefficients(right, v)


def _coefficients(side, v) -> tuple:
    # doit: ``cleared`` leaves its sums and products unevaluated
    poly = sympy.Poly(sympy.expand(exact(side).doit()), v)
    if poly.degree() > 2:
        raise quadratics.NotQuadraticError(f"{side} is past the square of {v}")
    return tuple(poly.coeff_monomial(v**n) for n in (2, 1, 0))


def one_side(left_terms, right_terms, isolate: str) -> sympy.Expr:
    """The two sides' terms brought to one side, divided by the common factor and
    signed so the square term leads positive: the quadratic a memo writes down."""
    _, v = letters(isolate)
    left, right = (
        sum(exact(c) * v**n for c, n in zip(terms, (2, 1, 0), strict=True))
        for terms in (left_terms, right_terms)
    )
    return quadratics.standard_form(left, right)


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
    "made_subject": lambda a, b, c, isolate: (made_subject(a, b, c, isolate),),
    "put_in": lambda expression, sub, isolate: (put_in(expression, sub, isolate),),
    "more_or_less": lambda than, amount, how: (more_or_less(than, amount, how),),
    "put_in_sides": put_in_sides,
    # ``expanded`` where neither side need have like terms (5y² + 10y = y² + 6), so
    # a step of its own: it is not always collecting
    "expanded_sides": lambda left, right, isolate: expanded(left, right, isolate),
    "isolated": lambda b, c, isolate: (isolated(b, c, isolate),),
    "substituted": lambda p, q, sub, isolate: (substituted(p, q, sub, isolate),),
    "cleared": cleared,
    "expanded": expanded,
    "one_side": lambda left_terms, right_terms, isolate: (
        one_side(left_terms, right_terms, isolate),
    ),
    "roots": lambda quadratic, isolate: (roots(quadratic, isolate),),
    "pairs": lambda values, sub, isolate: (pairs(values, sub, isolate),),
    "coordinates": coordinates,
}
