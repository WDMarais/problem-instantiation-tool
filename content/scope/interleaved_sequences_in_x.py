"""In-scope predicate (F1) for ``content.problems.interleaved_sequences_in_x``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

import sympy

from content.problems.interleaved_sequences_in_x import interleaved_sequences_in_x
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(interleaved_sequences_in_x)
def interleaved_sequences_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: six terms, a place, N and the sum of N terms to two decimal places. In
    scope when the odd places step by one amount in x and the even places by one ratio,
    the far place is even and N odd, and every x the rounded sum allows rounds to the
    same single decimal place: the terms are added one at a time."""
    p = instance.params
    x = sympy.Symbol("x")
    cs = [Fraction(int(sympy.sympify(t).coeff(x))) for t in p["terms"][::2]]
    ns = [Fraction(str(t)) for t in p["terms"][1::2]]
    reasons = []
    if cs[1] - cs[0] != cs[2] - cs[1] or cs[0] == 0:
        reasons.append("the odd places are not an arithmetic sequence in x")
    if 0 in ns or ns[1] * ns[1] != ns[0] * ns[2]:
        reasons.append("the even places are not a geometric sequence")
    if p["place"] % 2 or p["N"] % 2 == 0:
        reasons.append("the far place is odd, or N is even")
    if reasons:
        return reasons
    in_x, numbers = Fraction(0), Fraction(0)
    for i in range(p["N"]):
        j = i // 2
        if i % 2 == 0:
            in_x += cs[0] + j * (cs[1] - cs[0])
        else:
            numbers += ns[0] * (ns[1] / ns[0]) ** j
    total, half = Fraction(str(p["total"])), Fraction(1, 200)
    low, high = ((total + e - numbers) / in_x for e in (-half, half))
    if low <= 0:
        reasons.append("x is not positive")
    if round(low * 10) != round(high * 10):
        reasons.append("the rounded sum leaves two values of x to one decimal place")
    return reasons
