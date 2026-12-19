"""In-scope predicates (F1) for the problems in
``content.problems.series``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.series import find_n_from_sum as arith_series_find_n
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_ASERIES_A_RANGE = (1, 10)  # arith_series_find_n: first term a in [1, 10]
_ASERIES_D_RANGE = (1, 6)  # ... difference d in [1, 6]  (a>0, d>0 ⇒ unique positive n)
_ASERIES_N_RANGE = (5, 12)  # ... answer number-of-terms n in [5, 12]


@in_scope_of(arith_series_find_n)
def arith_series_find_n_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an arithmetic series (first term a, difference d) and the sum S_n of
    its first n terms; the tutee solves the quadratic d·n² + (2a − d)·n − 2·S_n = 0 for
    n. In scope when there is exactly ONE positive-integer n in band — a naive draw
    (e.g. a non-increasing partial-sum) leaks a second positive root or irrational n."""
    p = instance.params
    a, d, sn = p["a"], p["d"], p["sn"]
    reasons: list[str] = []
    a_lo, a_hi = _ASERIES_A_RANGE
    d_lo, d_hi = _ASERIES_D_RANGE
    if not (a_lo <= a <= a_hi):
        reasons.append(f"a={a} outside [{a_lo}, {a_hi}]")
    if not (d_lo <= d <= d_hi):
        reasons.append(f"d={d} outside [{d_lo}, {d_hi}]")
    A, B, C = d, 2 * a - d, -2 * sn
    if A == 0:
        reasons.append("d = 0: partial sum is linear, not a solvable quadratic in n")
        return reasons
    disc = B * B - 4 * A * C
    if disc < 0:
        reasons.append(f"discriminant {disc} < 0: no real n solves S_n = {sn}")
        return reasons
    root = math.isqrt(disc)
    if root * root != disc:
        reasons.append(f"discriminant {disc} is not a perfect square: n is irrational")
        return reasons
    positive_int_roots = []
    for sign in (root, -root):
        num = -B + sign
        if num % (2 * A) == 0:
            n = num // (2 * A)
            if n >= 1:
                positive_int_roots.append(n)
    positive_int_roots = sorted(set(positive_int_roots))
    if len(positive_int_roots) != 1:
        reasons.append(
            f"S_n = {sn} has {len(positive_int_roots)} positive-integer solutions "
            f"{positive_int_roots}: number of terms is ambiguous"
        )
        return reasons
    n = positive_int_roots[0]
    n_lo, n_hi = _ASERIES_N_RANGE
    if not (n_lo <= n <= n_hi):
        reasons.append(f"answer n={n} outside [{n_lo}, {n_hi}]")
    return reasons
