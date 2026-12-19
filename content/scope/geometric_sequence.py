"""In-scope predicates (F1) for the problems in
``content.problems.geometric_sequence``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.geometric_sequence import find_missing as geo_seq_find_missing
from content.problems.geometric_sequence import find_n as geo_seq_find_n
from content.problems.geometric_sequence import from_two_terms as geo_seq_from_two_terms
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_GEO_FIND_N_RANGE = (4, 8)  # geo_seq_find_n: answer index n (4 on a shrinking draw)
_GEO_R_ABS = (2, 3)  # geometric ratio magnitude |r| in {2, 3}
_GEO_SHRINK_Q_MAX = 4  # ... or a reciprocal 1/q, q up to 4 (radii halve, areas quarter)


@in_scope_of(geo_seq_find_n)
def geo_find_n_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a geometric sequence t1, t2, t3 and a target; the tutee solves
    a·r^(n−1) = target for the term index n. Recover r from the terms and divide the
    target down by r: it must bottom out at the first term for a unique integer n in
    band (a target that is not a·r^(n−1) means no term equals it)."""
    p = instance.params
    t1, t2, t3, target = p["t1"], p["t2"], p["t3"], p["target"]
    reasons: list[str] = []
    if t1 == 0 or t2 == 0:
        reasons.append("first term 0: not a geometric sequence")
        return reasons
    # Rational throughout: the ratio may be a reciprocal (a shrinking sequence),
    # where integer division silently reports r = 0 and every check passes.
    r = sympy.Rational(t2, t1)
    if sympy.Rational(t3, t2) != r:
        reasons.append(f"terms {t1}, {t2}, {t3} are not geometric")
        return reasons
    r_lo, r_hi = _GEO_R_ABS
    shrink_ok = r > 0 and (1 / r).is_Integer and 2 <= 1 / r <= _GEO_SHRINK_Q_MAX
    if not (r.is_Integer and r_lo <= abs(r) <= r_hi) and not shrink_ok:
        reasons.append(
            f"ratio r={r} is neither an integer with |r| in [{r_lo}, {r_hi}] nor "
            f"a reciprocal 1/q with q up to {_GEO_SHRINK_Q_MAX}"
        )
        return reasons
    quotient = sympy.Rational(target, t1)
    n_minus_1 = 0
    while quotient != 1 and n_minus_1 <= _GEO_FIND_N_RANGE[1]:
        quotient /= r
        n_minus_1 += 1
    if quotient != 1:
        reasons.append(
            f"target {target} is not a term a·r^(n−1): no integer n solves it"
        )
        return reasons
    n = n_minus_1 + 1
    n_lo, n_hi = _GEO_FIND_N_RANGE
    if not (n_lo <= n <= n_hi):
        reasons.append(f"answer index n={n} outside [{n_lo}, {n_hi}]")
    return reasons


@in_scope_of(geo_seq_find_missing)
def geo_find_missing_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three consecutive geometric terms with the middle blank — t_before,
    ?, t_after (positive by construction). The missing term is the geometric mean
    √(t_before·t_after); in scope when that product is a perfect square (integer mean,
    no surd) and the induced ratio √(t_after/t_before) is a valid integer in band."""
    p = instance.params
    tb, ta = p["t_before"], p["t_after"]
    reasons: list[str] = []
    if tb <= 0 or ta <= 0:
        reasons.append(
            f"non-positive terms t_before={tb}, t_after={ta}: ± mean ambiguity"
        )
        return reasons
    prod = tb * ta
    root = math.isqrt(prod)
    if root * root != prod:
        reasons.append(
            f"t_before·t_after = {prod} is not a perfect square: geometric mean is "
            f"irrational"
        )
        return reasons
    if ta % tb != 0:
        reasons.append(f"t_after/t_before = {ta}/{tb} is not r²: non-integer ratio")
        return reasons
    r_sq = ta // tb
    r = math.isqrt(r_sq)
    if r * r != r_sq:
        reasons.append(
            f"t_after/t_before = {r_sq} is not a perfect square: r irrational"
        )
        return reasons
    r_lo, r_hi = _GEO_R_ABS
    if not (r_lo <= r <= r_hi):
        reasons.append(f"ratio r={r} outside [{r_lo}, {r_hi}]")
    return reasons


@in_scope_of(geo_seq_from_two_terms)
def geo_from_two_terms_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two terms T_p and T_q of a geometric sequence (p < q). The tutee
    solves r^(q−p) = T_q/T_p for r, then a. In scope when r is a unique integer in
    band: the ratio must be an exact (q−p)-th power, and — crucially — an EVEN gap must
    not hide the sign of r (T_q/T_p > 0 leaves r = ±root indistinguishable). The stored
    answer r is cross-checked, so a draw whose r is not recoverable from the terms is
    caught."""
    p = instance.params
    pp, qq, tp, tq, stored_r = p["p"], p["q"], p["tp"], p["tq"], p["r"]
    reasons: list[str] = []
    if qq <= pp:
        reasons.append(f"term positions not increasing: p={pp}, q={qq}")
        return reasons
    if tp == 0:
        reasons.append("T_p = 0: not a geometric sequence")
        return reasons
    gap = qq - pp
    if tq % tp != 0:
        reasons.append(f"T_q/T_p = {tq}/{tp} is not integer: ratio is not r^(q−p)")
        return reasons
    ratio = tq // tp
    approx = round(abs(ratio) ** (1.0 / gap))
    r_abs = next(
        (c for c in (approx - 1, approx, approx + 1) if c > 0 and c**gap == abs(ratio)),
        None,
    )
    if r_abs is None:
        reasons.append(
            f"T_q/T_p = {ratio} is not a perfect (q−p)-th power: r irrational"
        )
        return reasons
    r_lo, r_hi = _GEO_R_ABS
    if not (r_lo <= r_abs <= r_hi):
        reasons.append(f"ratio |r|={r_abs} outside [{r_lo}, {r_hi}]")
    if gap % 2 == 0 and stored_r < 0:
        reasons.append(
            f"even gap {gap} hides the sign of r: stored r={stored_r} not recoverable "
            f"from T_p, T_q"
        )
    if abs(stored_r) != r_abs:
        reasons.append(f"stored r={stored_r} disagrees with recovered |r|={r_abs}")
    return reasons
