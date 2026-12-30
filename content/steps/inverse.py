"""
Steps for differentiating y = f(x) from first principles and inverting it on one
branch, as an op catalogue (``OPS``) the problem models' moves name.

First principles: the difference quotient (f(x + h) − f(x))/h, simplified until
the h in the denominator cancels, then h → 0. The inverse: swap x and y, make y²
the subject, take both square roots, and keep the one on the branch asked for.
Values are exact.
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.model import Op

X, Y, H = sympy.symbols("x y h")


class BranchError(ValueError):
    """``pick_branch`` was asked for a branch other than f⁻¹ ≤ 0 or f⁻¹ ≥ 0."""


def difference_quotient(f) -> sympy.Expr:
    """(f(x + h) − f(x))/h, the h cancelled: an expression in x and h."""
    return sympy.expand(sympy.cancel((f.subs(X, X + H) - f) / H))


def limit_h0(quotient) -> sympy.Expr:
    """The difference quotient's limit as h → 0."""
    return sympy.expand(sympy.limit(quotient, H, 0))


def halves(f) -> tuple[sympy.Interval, sympy.Interval]:
    """The two sides of the turning point, on each of which f is one-to-one."""
    (turn,) = sympy.solve(sympy.diff(f, X), X)
    return (sympy.Interval(-sympy.oo, turn), sympy.Interval(turn, sympy.oo))


def swap_xy(f) -> sympy.Expr:
    """x = f(y): the right side once x and y are swapped."""
    return f.subs(X, Y)


def y_subject(swapped) -> sympy.Expr:
    """y made the subject of x = my + c."""
    line = sympy.Poly(swapped, Y)
    if line.degree() != 1:
        raise ValueError(f"x = {swapped} is not x = my + c")
    m, c = line.all_coeffs()
    return sympy.expand((X - c) / m)


def y_squared(swapped) -> sympy.Expr:
    """y² made the subject of x = a·y²."""
    a = swapped.coeff(Y, 2)
    if swapped != a * Y**2:
        raise ValueError(f"x = {swapped} is not x = a·y²")
    return X / a


def both_roots(square) -> frozenset:
    """y = ±√(y²)."""
    root = sympy.sqrt(square)
    return frozenset({root, -root})


def pick_branch(roots, branch: str) -> sympy.Expr:
    """The root with f⁻¹ ≤ 0 (``"le"``) or f⁻¹ ≥ 0 (``"ge"``)."""
    if branch not in ("le", "ge"):
        raise BranchError(f"branch {branch!r} is not 'le' or 'ge'")
    (picked,) = [r for r in roots if (r.could_extract_minus_sign()) is (branch == "le")]
    return picked


OPS: dict[str, Op] = {
    "difference_quotient": lambda f: (difference_quotient(f),),
    "limit_h0": lambda quotient: (limit_h0(quotient),),
    "halves": lambda f: (halves(f),),
    "swap_xy": lambda f: (swap_xy(f),),
    "y_subject": lambda swapped: (y_subject(swapped),),
    "y_squared": lambda swapped: (y_squared(swapped),),
    "both_roots": lambda square: (both_roots(square),),
    "pick_branch": lambda roots, branch: (pick_branch(roots, branch),),
}
