"""In-scope predicates (F1) for the problems in
``content.problems.exponential_equation_two_unknowns``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.exponential_equation_two_unknowns import (
    exponential_equation_two_unknowns,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(exponential_equation_two_unknowns)
def exponential_equation_two_unknowns_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: p^(m+a) ± p^(m+b) = q^(n+c) ± q^(n+d), m and n integers. The
    tutee factors each side and matches prime powers to find m + n. In scope when p
    and q are different primes, a > b and c > d, and each side's bracket
    p^(a−b) ± 1 is a positive power of the *other* prime, so the equation has exactly
    one integer solution and the factoring finds it — checked independently of the
    generator (by SymPy's factorisation)."""
    g = instance.params
    reasons = []
    p, q = g["base_m"], g["base_n"]
    if not (sympy.isprime(p) and sympy.isprime(q) and p != q):
        return [f"bases {p} and {q} are not two different primes"]
    for v, own, other in (("m", p, q), ("n", q, p)):
        hi, lo, sign = g[f"hi_{v}"], g[f"lo_{v}"], g[f"sign_{v}"]
        if not all(isinstance(x, int) for x in (hi, lo)) or hi <= lo:
            reasons.append(f"{v}'s exponents {v}+{hi}, {v}+{lo} do not factor")
            continue
        if sign not in (1, -1):
            reasons.append(f"{v}'s side is not a sum or difference")
            continue
        bracket = own ** (hi - lo) + sign
        if bracket < 2 or set(sympy.factorint(bracket)) != {other}:
            reasons.append(f"{v}'s bracket {bracket} is not a power of {other}")
    return reasons
