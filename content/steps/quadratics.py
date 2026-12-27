"""
Steps for solving a quadratic equation or inequality, and an equation with a surd
that squares to one, as an op catalogue (``OPS``) the problem models' moves name.

A quadratic is an expression in one letter, read as "= 0" (or against 0 in an
inequality); an equation not yet in that form is its two sides. Values are exact
until ``rounded``, which gives a root as the calculator does.

A factorised quadratic is its constant and the set of its linear factors, not one
expression: as an expression it equals the quadratic it came from, so a check
could not tell the factors from the question copied out.
"""

from __future__ import annotations

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op


class NotQuadraticError(ValueError):
    """An expression that is not a quadratic in one letter."""


class NotFactorableError(ValueError):
    """A quadratic with no linear factors over the rationals."""


class NotTwoValuesError(ValueError):
    """The sign analysis was given other than two critical values."""


def _poly(quadratic) -> sympy.Poly:
    expr = sympy.expand(exact(quadratic))
    if len(expr.free_symbols) != 1:
        raise NotQuadraticError(f"{quadratic} is not in one letter")
    (letter,) = expr.free_symbols
    if not expr.is_polynomial(letter) or sympy.degree(expr, letter) != 2:
        raise NotQuadraticError(f"{quadratic} is not a quadratic")
    return sympy.Poly(expr, letter)


def standard_form(left, right) -> sympy.Expr:
    """left = right brought to one side, divided by its common factor and signed so
    the square term leads positive: the quadratic a memo writes "= 0"."""
    _, prim = _poly(exact(left) - exact(right)).primitive()
    return (-prim if prim.LC() < 0 else prim).as_expr()


def discriminant(quadratic) -> sympy.Expr:
    """b² − 4ac, with a, b and c read off the quadratic."""
    a, b, c = _poly(quadratic).all_coeffs()
    return b * b - 4 * a * c


def formula_roots(quadratic, disc) -> tuple[sympy.Expr, sympy.Expr]:
    """(−b − √D)/2a and (−b + √D)/2a, exact (a > 0 puts the smaller first)."""
    a, b, _ = _poly(quadratic).all_coeffs()
    root = sympy.sqrt(exact(disc))
    return (-b - root) / (2 * a), (-b + root) / (2 * a)


def rounded(value) -> float:
    """A root to two decimal places. An irrational root is never a tie."""
    return round(float(value), 2)


def factorised(quadratic) -> tuple[sympy.Expr, frozenset]:
    """The constant and the linear factors: 2x² − 8 is 2 and {x − 2, x + 2}. Each
    factor has whole coefficients with no common factor and leads positive."""
    constant, factors = _poly(quadratic).factor_list()
    if any(f.degree() != 1 for f, _ in factors):
        raise NotFactorableError(f"{quadratic} has no rational factors")
    return constant, frozenset(f.as_expr() for f, _ in factors)


def critical_values(factors) -> frozenset:
    """The values that make a factor 0: where the expression can change sign."""
    return frozenset(root for f in factors for root in sympy.solve(f))


def where_holds(quadratic, critical, relation: str) -> sympy.Set:
    """The x-values where the quadratic is < 0, ≤ 0, > 0 or ≥ 0 (``relation``), from
    its critical values and the way its parabola opens."""
    if len(critical) != 2:
        raise NotTwoValuesError(f"critical values {critical}")
    lo, hi = sorted(critical)
    opens_up = _poly(quadratic).LC() > 0
    closed = relation in ("le", "ge")
    if opens_up == (relation in ("lt", "le")):
        return sympy.Interval(lo, hi, left_open=not closed, right_open=not closed)
    return sympy.Union(
        sympy.Interval(-sympy.oo, lo, right_open=not closed),
        sympy.Interval(hi, sympy.oo, left_open=not closed),
    )


def isolate_radical(moved, total) -> sympy.Expr:
    """√(…) + moved = total: what the surd alone equals."""
    return exact(total) - exact(moved)


def square_sides(radicand, side) -> tuple[sympy.Expr, sympy.Expr]:
    """√radicand = side squared: radicand = side²."""
    return exact(radicand), exact(side) ** 2


def roots(quadratic) -> frozenset:
    """The quadratic's real roots (one, when they are equal)."""
    p = _poly(quadratic)
    return frozenset(r for r in sympy.roots(p) if r.is_real)


def survivors(candidates, radicand, side) -> frozenset:
    """The candidates that satisfy √radicand = side, the surd read as the
    non-negative root: squaring can let in others."""
    (letter,) = exact(radicand).free_symbols
    return frozenset(
        t
        for t in candidates
        if sympy.sqrt(exact(radicand).subs(letter, t))
        == sympy.expand(exact(side).subs(letter, t))
    )


OPS: dict[str, Op] = {
    "standard_form": lambda left, right: (standard_form(left, right),),
    # by the formula
    "discriminant": lambda quadratic: (discriminant(quadratic),),
    "formula_roots": formula_roots,
    "rounded": lambda value: (rounded(value),),
    # an inequality, by factors and sign
    "factorised": factorised,
    "critical_values": lambda factors: (critical_values(factors),),
    "where_holds": lambda quadratic, critical, relation: (
        where_holds(quadratic, critical, relation),
    ),
    # an equation with one surd
    "isolate_radical": lambda moved, total: (isolate_radical(moved, total),),
    "square_sides": square_sides,
    "roots": lambda quadratic: (roots(quadratic),),
    "survivors": lambda candidates, radicand, side: (
        survivors(candidates, radicand, side),
    ),
}
