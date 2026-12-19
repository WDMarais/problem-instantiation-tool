"""In-scope predicates (F1) for the problems in
``content.problems.factorised_roots``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.factorised_roots import factorised_roots
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(factorised_roots)
def factorised_roots_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: k·(x − m)(x − n) = 0, already factorised. The tutee reads the
    roots off, one factor at a time. In scope when k is a nonzero whole number,
    m and n are whole numbers, and the stored roots are the equation's — solved
    here by sympy from the product, independently of the generator."""
    g = instance.params
    k, m, n = g["k"], g["m"], g["n"]
    reasons = []
    for name, value in (("k", k), ("m", m), ("n", n)):
        if not isinstance(value, int) or isinstance(value, bool):
            reasons.append(f"{name} = {value!r} is not a whole number")
    if reasons:
        return reasons
    if k == 0:
        return ["k = 0: the equation holds for every x"]
    x = sympy.Symbol("x")
    roots = set(sympy.solve(k * (x - m) * (x - n), x))
    if set(g["roots"]) != roots:
        reasons.append(f"the roots {sorted(g['roots'])} are not {sorted(roots)}")
    return reasons
