"""In-scope predicates (F1) for the problems in
``content.problems.exp_trig_quadratic``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
from fractions import Fraction

from content.problems.exp_trig_quadratic import exp_trig_quadratic
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(exp_trig_quadratic)
def exp_trig_quadratic_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a^(A sin²x) over or with c·a^(B sin x) equal to 1, and a sign
    condition on sin x; the general solution. The tutee equates exponents,
    factorises a quadratic in sin x and keeps the root the condition allows. In
    scope when c is a power of a, the quadratic has rational roots, exactly one of
    them satisfies the condition and lies in [−1; 1], and every printed base angle
    has that sine — checked from the printed numbers, independently of the
    generator."""
    p = instance.params
    reasons = []
    a, c = p["base"], p["c"]
    m = round(math.log(c, a))
    if a**m != c:
        reasons.append(f"{c} is not a power of {a}")
    A, B = p["a_coef"], p["b_coef"]
    disc = B * B + 4 * A * m
    if math.isqrt(disc) ** 2 != disc:
        reasons.append(f"{A}s² − {B}s − {m} does not factorise over ℚ")
        return reasons
    roots = [Fraction(B + s * math.isqrt(disc), 2 * A) for s in (-1, 1)]
    ok = [r for r in roots if (r > 0) == (p["sign"] > 0) and r != 0 and abs(r) <= 1]
    if len(ok) != 1:
        reasons.append(f"roots {roots}: {len(ok)} satisfy the condition")
        return reasons
    for x in p["base_angles"]:
        if not math.isclose(math.sin(math.radians(float(x))), ok[0], abs_tol=1e-4):
            reasons.append(f"sin {x}° is not {ok[0]}")
    return reasons
