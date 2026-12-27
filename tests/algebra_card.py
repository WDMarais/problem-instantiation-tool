"""Reading an algebra card's printed equation back as SymPy, for tests that work the
answers out from what the student sees. Not a test module."""

from __future__ import annotations

import re

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)

X, Y = sympy.symbols("x y")
_IMPLICIT = (*standard_transformations, implicit_multiplication)


def read_expr(tex: str) -> sympy.Expr:
    """``- 2 x^{2} + 3x``, ``\\sqrt{5 x + 1} - x``: the forms the cards print."""
    s = re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", tex)
    s = re.sub(r"\^\{(\d+)\}", r"**\1", s).replace("^", "**")
    assert "\\" not in s and "{" not in s, tex
    return parse_expr(s, {"x": X, "y": Y}, transformations=_IMPLICIT)


def read_equation(tex: str) -> tuple[sympy.Expr, sympy.Expr]:
    """The two sides of a printed equation."""
    left, right = tex.split("=")
    return read_expr(left), read_expr(right)
