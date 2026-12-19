"""In-scope predicates (F1) for the problems in
``content.problems.arithmetic_sequence``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.arithmetic_sequence import find_missing as arith_seq_find_missing
from content.problems.arithmetic_sequence import find_n as arith_seq_find_n
from content.problems.arithmetic_sequence import (
    from_two_terms as arith_seq_from_two_terms,
)
from content.problems.arithmetic_sequence import nth_term_formula
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_ARITH_A_BOUND = 20  # arithmetic_sequence draws a in [-20, 20]
_ARITH_D_BOUND = 10  # ... and d in [-10, 10] \ {0}


@in_scope_of(nth_term_formula)
def arith_nth_term_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented problem: the first three terms t1, t2, t3. Recompute the common
    difference from the presented terms and demand a genuine arithmetic sequence with
    non-zero integer d, first term and d within band."""
    p = instance.params
    t1, t2, t3 = p["t1"], p["t2"], p["t3"]
    reasons: list[str] = []

    d = t2 - t1
    if t3 - t2 != d:
        reasons.append(
            f"terms {t1}, {t2}, {t3} are not arithmetic (gaps {d} vs {t3 - t2})"
        )
    if d == 0:
        reasons.append("common difference 0: constant sequence, excluded")
    if abs(d) > _ARITH_D_BOUND:
        reasons.append(f"|d|={abs(d)} exceeds bound {_ARITH_D_BOUND}")
    if abs(t1) > _ARITH_A_BOUND:
        reasons.append(f"|a|={abs(t1)} exceeds bound {_ARITH_A_BOUND}")
    return reasons


# ── sequence solve-mode family (ladder 3) ───────────────────────────────────────
#
# Each of these is a *solve-for-the-unknown* draw: the answer (a term index n, a
# missing middle term, a first term / ratio) is derived, and its cleanliness rests on
# a generator invariant (monotonicity, a positive geometric mean, an odd gap for a
# negative ratio). The predicate re-derives that answer from the *presented* terms and
# demands it is unique, integer, and in band — so a construction regression that widens
# a range and leaks a non-integer / ambiguous / sign-hidden solve is caught here.
_ARITH_FIND_N_RANGE = (5, 50)  # arith_seq_find_n: answer index n in [5, 50]
_ARITH_MISS_D_BOUND = 10  # find_missing / from_two_terms share the arith |d| ≤ 10 band
_ARITH_FROM2T_A_BOUND = 15  # arith_seq_from_two_terms: first term a in [−15, 15]


@in_scope_of(arith_seq_find_n)
def arith_find_n_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an arithmetic sequence (first term a, difference d) and a target;
    the tutee solves a + (n−1)d = target for the term index n. Read a, d, target — the
    answer must be a positive integer in band (non-integer ⇒ no term equals it)."""
    p = instance.params
    a, d, target = p["a"], p["d"], p["target"]
    reasons: list[str] = []
    if d == 0:
        reasons.append("common difference 0: 'which term' is undefined")
        return reasons
    if abs(d) > _ARITH_MISS_D_BOUND:
        reasons.append(f"|d|={abs(d)} exceeds bound {_ARITH_MISS_D_BOUND}")
    if abs(a) > _ARITH_A_BOUND:
        reasons.append(f"|a|={abs(a)} exceeds bound {_ARITH_A_BOUND}")
    num = target - a
    if num % d != 0:
        reasons.append(
            f"(target − a)/d = ({num})/({d}) is not an integer: no term equals {target}"
        )
        return reasons
    n = num // d + 1
    n_lo, n_hi = _ARITH_FIND_N_RANGE
    if n < 1:
        reasons.append(f"solved index n={n} is not a positive term")
    elif not (n_lo <= n <= n_hi):
        reasons.append(f"answer index n={n} outside [{n_lo}, {n_hi}]")
    return reasons


@in_scope_of(arith_seq_find_missing)
def arith_find_missing_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three consecutive arithmetic terms with the middle blank — t_before,
    ?, t_after. The missing term is the average (t_before + t_after)/2; it must be an
    integer (the gap t_after − t_before is even = 2d), with a nonzero d in band."""
    p = instance.params
    tb, ta = p["t_before"], p["t_after"]
    reasons: list[str] = []
    gap = ta - tb
    if gap % 2 != 0:
        reasons.append(
            f"gap t_after − t_before = {gap} is odd: middle term (t_b+t_a)/2 is not "
            f"an integer"
        )
        return reasons
    d = gap // 2
    if d == 0:
        reasons.append("common difference 0: constant run, excluded")
    if abs(d) > _ARITH_MISS_D_BOUND:
        reasons.append(f"|d|={abs(d)} exceeds bound {_ARITH_MISS_D_BOUND}")
    return reasons


@in_scope_of(arith_seq_from_two_terms)
def arith_from_two_terms_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two terms T_p and T_q of an arithmetic sequence (p < q). The tutee
    solves d = (T_q − T_p)/(q − p) then a = T_p − (p−1)d. In scope when d is a nonzero
    integer in band and a is in band — a naive draw leaks a non-integer d."""
    p = instance.params
    pp, qq, tp, tq = p["p"], p["q"], p["tp"], p["tq"]
    reasons: list[str] = []
    if qq <= pp:
        reasons.append(f"term positions not increasing: p={pp}, q={qq}")
        return reasons
    span = qq - pp
    if (tq - tp) % span != 0:
        reasons.append(
            f"d = (T_q − T_p)/(q − p) = ({tq - tp})/({span}) is not an integer"
        )
        return reasons
    d = (tq - tp) // span
    if d == 0:
        reasons.append("common difference 0: constant sequence, excluded")
    if abs(d) > _ARITH_MISS_D_BOUND:
        reasons.append(f"|d|={abs(d)} exceeds bound {_ARITH_MISS_D_BOUND}")
    a = tp - (pp - 1) * d
    if abs(a) > _ARITH_FROM2T_A_BOUND:
        reasons.append(f"first term a={a} exceeds bound {_ARITH_FROM2T_A_BOUND}")
    return reasons
