"""
Steps on a rectangle inside margins (a printed area on a page), as an op catalogue
(``OPS``) the problem models' moves name (``problem_instantiation_tool.model``).

A rectangle of known area with one side x has its other side area / x; a margin of
m on each end of a side adds 2m to it; and the page's area is the product of the
two padded sides, expanded. Differentiating and solving the result use
``content.steps.cubic``.
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.model import Op


def other_side(area, side) -> sympy.Expr:
    """A rectangle's other side from its area and one side."""
    return sympy.sympify(area) / side


def padded(length, margin) -> sympy.Expr:
    """A side with a margin of ``margin`` at each end."""
    return length + 2 * margin


OPS: dict[str, Op] = {
    "other_side": lambda area, side: (other_side(area, side),),
    "padded": lambda length, margin: (padded(length, margin),),
}
