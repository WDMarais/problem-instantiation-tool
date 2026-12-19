"""In-scope predicates (F1) for the problems in
``content.problems.cumulative_skew_missing``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import statistics
from fractions import Fraction

from content.problems.cumulative_skew_missing import cumulative_skew_missing
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cumulative_skew_missing)
def cumulative_skew_missing_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cumulative frequency table in five equal classes from 0, and
    n − 1 quiz scores with the mean of all n. The tutee reads off the total and a
    count between two boundaries, takes differences for the histogram, calls the
    skew by mean against median, then finds the missing score, σ and the count
    outside one σ. In scope when the running totals rise in equal classes, every
    stored answer agrees with a refit from the printed numbers, a skewed shape's
    mean and median are clearly apart (a symmetric one mirrors), the missing score
    is a real score, and no score sits on x̄ ± σ — checked independently of the
    generator."""
    p = instance.params
    reasons: list[str] = []
    uppers, cum = list(p["uppers"]), list(p["cum"])
    w = uppers[0]
    if uppers != [w * (i + 1) for i in range(len(uppers))] or len(uppers) != 5:
        reasons.append("the classes are not five equal widths from 0")
    freqs = [b - a for a, b in zip([0, *cum[:-1]], cum)]
    if any(f < 1 for f in freqs):
        reasons.append("the running totals do not rise in every class")
        return reasons
    if p["total"] != cum[-1]:
        reasons.append("the total is not the last running total")
    at = dict(zip(uppers, cum))
    lo, hi = p["between_lo"], p["between_hi"]
    if lo not in at or hi not in at or not lo < hi:
        reasons.append("the count's limits are not two class boundaries")
    elif p["between"] != at[hi] - at[lo]:
        reasons.append("the count between disagrees with the table")
    n = cum[-1]
    mean = sum(Fraction(f) * (u - Fraction(w, 2)) for f, u in zip(freqs, uppers)) / n
    half = Fraction(n, 2)
    k = next(i for i, c in enumerate(cum) if c >= half)
    below = cum[k - 1] if k else 0
    median = (uppers[k] - w) + (half - below) / freqs[k] * w
    if freqs == freqs[::-1]:
        want = "symmetric"
    elif abs(mean - median) < Fraction(w, 40):
        want = None
        reasons.append("the mean and the median are too close to call the skew")
    else:
        want = "positively skewed" if mean > median else "negatively skewed"
    if want is not None and p["skew"] != want:
        reasons.append(f"the data are {want}, not {p['skew']}")
    shown, m, k_n = list(p["shown"]), p["mean_given"], p["n_scores"]
    if len(shown) != k_n - 1:
        reasons.append("the scores shown are not all but one")
    x = k_n * m - sum(shown)
    if x < 0:
        reasons.append("the missing score would be negative")
    if p["missing"] != x:
        reasons.append("the missing score disagrees with the mean")
    scores = [*shown, x]
    sd = statistics.pstdev(scores)
    if abs(float(p["sd"]) - sd) > 0.006:
        reasons.append("σ disagrees with the scores")
    if any(abs(abs(v - m) - sd) < 0.02 for v in scores):
        reasons.append("a score sits on the edge of one σ")
    if p["outside"] != sum(abs(v - m) > sd for v in scores):
        reasons.append("the count outside one σ disagrees with the scores")
    return reasons
