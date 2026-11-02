"""
Steps on sequences and series, as an op catalogue (``OPS``) the problem models'
moves name (``problem_instantiation_tool.model``).

Terms and sums of whole-number series stay ints, so a generator that stores an
int keeps doing so. A general term is a SymPy expression in n.

Each step raises a named error on a sequence it cannot answer (terms that are not
arithmetic, a value that is not a term), not something quietly wrong. Making sure
the draw avoids those is the generator's job.
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.model import Op

n = sympy.Symbol("n")


class NotArithmeticError(ValueError):
    """``common_difference`` was given terms whose differences are not all equal."""


class NotATermError(ValueError):
    """``which_term`` was given a value that no term of the sequence takes: n
    comes out a fraction, or not positive."""


def common_difference(terms) -> int:
    """d from consecutive terms; every gap must be the same."""
    gaps = {b - a for a, b in zip(terms, terms[1:])}
    if len(gaps) != 1:
        raise NotArithmeticError(f"{terms}: the differences are {sorted(gaps)}")
    return gaps.pop()


def arith_term(a, d, k):
    """Tₖ = a + (k − 1)d."""
    return a + (k - 1) * d


def arith_general_term(a, d) -> sympy.Expr:
    """Tₙ = a + (n − 1)d, expanded to dn + (a − d)."""
    return sympy.expand(a + (n - 1) * d)


def arith_sum(a, d, k):
    """Sₖ = k/2 [2a + (k − 1)d]. Whole a and d give a whole sum: k or k − 1 is
    even."""
    total = k * (2 * a + (k - 1) * d)
    return total // 2 if isinstance(total, int) else total / 2


def which_term(general_term, value) -> int:
    """The n with Tₙ = value, for a general term linear in n."""
    roots = sympy.solve(sympy.Eq(general_term, value), n)
    if len(roots) != 1 or not roots[0].is_integer or roots[0] < 1:
        raise NotATermError(f"{general_term} = {value} gives n in {roots}")
    return int(roots[0])


OPS: dict[str, Op] = {
    "common_difference": lambda terms: (common_difference(terms),),
    "arith_term": lambda a, d, k: (arith_term(a, d, k),),
    "arith_general_term": lambda a, d: (arith_general_term(a, d),),
    "arith_sum": lambda a, d, k: (arith_sum(a, d, k),),
    # set Tₙ equal to the value and solve the linear equation for n
    "which_term": lambda general_term, value: (which_term(general_term, value),),
    # what is left of one sum when another is taken from it
    "subtract": lambda whole, part: (whole - part,),
}
