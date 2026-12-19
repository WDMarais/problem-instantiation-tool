"""In-scope predicates (F1) for the problems in
``content.problems.nonlinear_simultaneous``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.nonlinear_simultaneous import (
    nonlinear_simultaneous,
    nonlinear_simultaneous_conic,
)
from content.scope import in_scope_of
from content.scope._shared import _integer_roots
from problem_instantiation_tool.schemas import ProblemInstance

_NLS_X_BOUND = 5  # nonlinear_simultaneous draws intersection x-values in [−5, 5]


@in_scope_of(nonlinear_simultaneous)
def nonlinear_simultaneous_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: y=mx+k and y=x²+px+q. Equate to x²+(p−m)x+(q−k)=0, re-solve for the
    intersection x-values, back-substitute into the line for y, and cross-check the
    stored x-values and (x, y) pairs."""
    p = instance.params
    m, k, pp, qq = p["m"], p["k"], p["p"], p["q"]
    reasons: list[str] = []
    if m == 0:
        reasons.append("m = 0: a horizontal line hides the pairing skill")
    roots, bad = _integer_roots(1, pp - m, qq - k)
    if bad:
        reasons.append(bad.replace("roots", "intersection x-values"))
        return reasons
    xs = frozenset(roots)
    if len(xs) < 2:
        reasons.append("line is tangent (one intersection): not the two-pair scope")
    for x in xs:
        if abs(x) > _NLS_X_BOUND:
            reasons.append(f"intersection x={x} exceeds band {_NLS_X_BOUND}")
    pairs = frozenset({(x, m * x + k) for x in xs})
    if xs != p["x_values"]:
        reasons.append(f"stored x-values {set(p['x_values'])} ≠ {set(xs)}")
    if pairs != p["solution_pairs"]:
        reasons.append(f"stored pairs {set(p['solution_pairs'])} ≠ {set(pairs)}")
    return reasons


_NLS_CONIC_MAX_DENOM = 4  # a half, a third or a quarter — what a paper prints
_NLS_CONIC_MAX_COORD = 8


@in_scope_of(nonlinear_simultaneous_conic)
def nonlinear_simultaneous_conic_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax+by=c and Ax²+Bxy+Cy²=D. Eliminate whichever variable has a unit
    coefficient in the line, solve the resulting quadratic by its discriminant in
    exact integers, and cross-check the stored x-values and (x, y) pairs.

    Independent of the construction, which walks the line from a chosen point and
    never forms this quadratic."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    cA, cB, cC, d = p["A"], p["B"], p["C"], p["D"]
    reasons: list[str] = []
    if cB == 0 or cC == 0:
        reasons.append("no xy or no y² term: not the general second-degree partner")
    if a == 0 or b == 0:
        reasons.append("axis-parallel line: the two pairs would share a coordinate")
        return reasons
    if abs(a) != 1 and abs(b) != 1:
        reasons.append(
            f"line {a}x + {b}y = {c} has no unit coefficient: fractional substitution"
        )
        return reasons

    # Coefficients of the quadratic in the surviving variable v, as integers.
    if abs(b) == 1:  # y = (c − a·x)/b = s·c − s·a·x with s = b
        s = b
        k0, k1 = s * c, -s * a  # y = k0 + k1·x
        qa = cA + cB * k1 + cC * k1 * k1
        qb = cB * k0 + 2 * cC * k0 * k1
        qc = cC * k0 * k0 - d
    else:  # x = (c − b·y)/a with a = ±1
        s = a
        k0, k1 = s * c, -s * b  # x = k0 + k1·y
        qa = cA * k1 * k1 + cB * k1 + cC
        qb = 2 * cA * k0 * k1 + cB * k0
        qc = cA * k0 * k0 - d
    if qa == 0:
        reasons.append("substitution leaves a linear equation: at most one pair")
        return reasons
    disc = qb * qb - 4 * qa * qc
    if disc <= 0:
        reasons.append(f"discriminant {disc} ≤ 0: fewer than two real pairs")
        return reasons
    root = math.isqrt(disc)
    if root * root != disc:
        reasons.append(f"discriminant {disc} is not a perfect square: irrational pairs")
        return reasons
    vs = [sympy.Rational(-qb + sg * root, 2 * qa) for sg in (1, -1)]
    if abs(b) == 1:
        pairs = frozenset((v, k0 + k1 * v) for v in vs)
    else:
        pairs = frozenset((k0 + k1 * v, v) for v in vs)
    for x, y in pairs:
        if max(x.q, y.q) > _NLS_CONIC_MAX_DENOM:
            reasons.append(
                f"pair ({x}, {y}) has a denominator over {_NLS_CONIC_MAX_DENOM}"
            )
        if max(abs(x), abs(y)) > _NLS_CONIC_MAX_COORD:
            reasons.append(f"pair ({x}, {y}) exceeds band {_NLS_CONIC_MAX_COORD}")
    xs = frozenset(x for x, _ in pairs)
    if len(xs) < 2 or len({y for _, y in pairs}) < 2:
        reasons.append("the two pairs share a coordinate: the pairing skill is hidden")
    if xs != p["x_values"]:
        reasons.append(f"stored x-values {set(p['x_values'])} ≠ {set(xs)}")
    if pairs != p["solution_pairs"]:
        reasons.append(f"stored pairs {set(p['solution_pairs'])} ≠ {set(pairs)}")
    return reasons
