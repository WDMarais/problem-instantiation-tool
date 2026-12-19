"""In-scope predicates (F1) for the problems in
``content.problems.quadratic_inequality``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
from fractions import Fraction

from content.problems.quadratic_inequality import (
    quadratic_inequality,
    quadratic_inequality_rational,
)
from content.scope import in_scope_of
from content.scope._shared import _QUAD_AB_COEFF, _integer_roots
from problem_instantiation_tool.schemas import ProblemInstance

# ── quadratics family (ladder 2) ─────────────────────────────────────────────────
#
# Each predicate re-solves the *presented* problem via the discriminant, independent of
# the generator's (usually backward) construction, and cross-checks the stored
# set/categorical answer against that independent re-derivation. The leak these guard is
# a draw whose roots are irrational / non-integer / out-of-band, or whose stored
# categorical answer (region, nature, valid-set) disagrees with the shown coefficients.

_QUAD_INEQ_ROOT_BOUND = 8  # quadratic_inequality draws distinct roots in [−8, 8]


@in_scope_of(quadratic_inequality)
def quadratic_inequality_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax²+bx+c ⧠ 0. Re-derive the two critical values and the sign-analysis
    region from a, b, c and the direction, independent of construction."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    reasons: list[str] = []
    if abs(a) > _QUAD_AB_COEFF or a == 0:
        reasons.append(f"a={a} outside {{±1, ±2}}")
    roots, bad = _integer_roots(a, b, c)
    if bad:
        reasons.append(bad)
        return reasons
    r1, r2 = roots
    if r1 == r2:
        reasons.append("double root: this archetype teaches two distinct roots")
    for r in roots:
        if abs(r) > _QUAD_INEQ_ROOT_BOUND:
            reasons.append(f"critical value {r} exceeds band {_QUAD_INEQ_ROOT_BOUND}")
    # Independent sign analysis: positive OUTSIDE the roots iff the parabola opens up.
    wants_positive = p["direction"] in (">", ">=")
    expected = "outside" if (wants_positive == (a > 0)) else "between"
    if p["region"] != expected:
        reasons.append(
            f"stored region '{p['region']}' ≠ sign-analysis result '{expected}'"
        )
    return reasons


_QUAD_INEQ_RAT_DENOM = 5  # the p/q variant: each critical value's denominator ≤ 5


@in_scope_of(quadratic_inequality_rational)
def quadratic_inequality_rational_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax²+bx+c ⧠ 0 with rational, not both integer, critical values.
    Re-derive the roots from the discriminant and the region from a's sign and the
    direction, independent of construction."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    reasons: list[str] = []
    disc = b * b - 4 * a * c
    if a == 0 or disc <= 0:
        return [f"a={a}, Δ={disc}: not two distinct real roots"]
    sq = math.isqrt(disc)
    if sq * sq != disc:
        return [f"Δ={disc} is not a perfect square: irrational critical values"]
    roots = sorted({Fraction(-b - sq, 2 * a), Fraction(-b + sq, 2 * a)})
    if all(r.denominator == 1 for r in roots):
        reasons.append(f"critical values {roots} are both integers: the sibling's job")
    for r in roots:
        if abs(r) > _QUAD_INEQ_ROOT_BOUND:
            reasons.append(f"critical value {r} exceeds band {_QUAD_INEQ_ROOT_BOUND}")
        if r.denominator > _QUAD_INEQ_RAT_DENOM:
            reasons.append(f"critical value {r}: denominator > {_QUAD_INEQ_RAT_DENOM}")
    if {Fraction(int(v.p), int(v.q)) for v in p["critical_values"]} != set(roots):
        reasons.append(f"stored critical values ≠ {roots}")
    content = math.gcd(math.gcd(a, b), c)
    if content > _QUAD_AB_COEFF:
        reasons.append(f"common factor {content} outside {{1, 2}}")
    wants_positive = p["direction"] in (">", ">=")
    expected = "outside" if (wants_positive == (a > 0)) else "between"
    if p["region"] != expected:
        reasons.append(
            f"stored region '{p['region']}' ≠ sign-analysis result '{expected}'"
        )
    return reasons
