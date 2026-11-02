"""
Steps on sequences and series, as an op catalogue (``OPS``) the problem models'
moves name (``problem_instantiation_tool.model``).

Terms and sums of whole-number series stay ints, so a generator that stores an
int keeps doing so. A general term is a SymPy expression in n. A quadratic's a
and b are halves when its second difference is odd (an exact Rational, never a
float); its terms stay whole.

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


class NotLinearError(ValueError):
    """``boundary_n`` was given a derivative that is not linear in n."""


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


def _whole(x):
    """An exact value as an int when it is one, else as a SymPy Rational."""
    x = sympy.Rational(x)
    return int(x) if x.q == 1 else x


def difference_into(f1, s, k):
    """Tₖ − Tₖ₋₁ for a quadratic pattern whose first differences start at f1 and
    grow by s: the (k − 1)th first difference, f1 + (k − 2)s."""
    return f1 + (k - 2) * s


def quad_a(s):
    """2a = s: the second difference is twice the coefficient of n²."""
    return _whole(sympy.Rational(s, 2))


def quad_b(a, f1):
    """3a + b = T₂ − T₁, the first first difference."""
    return _whole(f1 - 3 * a)


def quad_c(a, b, m, t_m):
    """c from one known term: a·m² + b·m + c = Tₘ."""
    return _whole(t_m - a * m**2 - b * m)


def quad_c_from_first(a, b, t1):
    """c from T₁ = a + b + c."""
    return _whole(t1 - a - b)


def term_by_differences(t1, f1, s, k):
    """Tₖ as T₁ plus the first k − 1 first differences, added one at a time."""
    total = t1
    for j in range(1, k):
        total += f1 + (j - 1) * s
    return total


def derivative_n(general_term) -> sympy.Expr:
    """Tₙ′, treating n as continuous."""
    return sympy.diff(general_term, n)


def boundary_n(derivative):
    """The n where a linear Tₙ′ is zero: its sign is fixed on either side."""
    roots = sympy.solve(derivative, n)
    if len(roots) != 1 or sympy.degree(derivative, n) != 1:
        raise NotLinearError(f"{derivative} is not linear in n")
    return _whole(roots[0])


def quad_general_term(a, b, c) -> sympy.Expr:
    """Tₙ = an² + bn + c."""
    return a * n**2 + b * n + c


OPS: dict[str, Op] = {
    "common_difference": lambda terms: (common_difference(terms),),
    "arith_term": lambda a, d, k: (arith_term(a, d, k),),
    "arith_general_term": lambda a, d: (arith_general_term(a, d),),
    "arith_sum": lambda a, d, k: (arith_sum(a, d, k),),
    # set Tₙ equal to the value and solve the linear equation for n
    "which_term": lambda general_term, value: (which_term(general_term, value),),
    # what is left of one sum when another is taken from it
    "subtract": lambda whole, part: (whole - part,),
    # the first difference that leads into Tₖ, read off the arithmetic sequence
    # of first differences
    "difference_into": lambda f1, s, k: (difference_into(f1, s, k),),
    "quad_a": lambda s: (quad_a(s),),
    "quad_b": lambda a, f1: (quad_b(a, f1),),
    "quad_c": lambda a, b, m, t_m: (quad_c(a, b, m, t_m),),
    "quad_general_term": lambda a, b, c: (quad_general_term(a, b, c),),
    "quad_c_from_first": lambda a, b, t1: (quad_c_from_first(a, b, t1),),
    "term_by_differences": lambda t1, f1, s, k: (term_by_differences(t1, f1, s, k),),
    "derivative_n": lambda general_term: (derivative_n(general_term),),
    # where Tₙ′ changes sign: past it the pattern only rises (or only falls)
    "boundary_n": lambda derivative: (boundary_n(derivative),),
}
