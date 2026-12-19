"""In-scope predicates (F1) for the problems in
``content.problems.grouped_absent``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.grouped_absent import grouped_absent
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(grouped_absent)
def grouped_absent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a five-class table (a ≤ x < b), a boundary b, two classes the
    absentees split between and the mean M with them. The tutee totals the column,
    counts below b, and solves the mean equation for k. In scope when every answer
    follows from the table, half of k is a whole number of learners, and k is the
    only solution — checked independently of the generator."""
    p = instance.params
    reasons = []
    freqs = p["freqs"]
    lows = [int(lab.split("≤")[0]) for lab in p["labels"]]
    highs = [int(lab.split("<")[1]) for lab in p["labels"]]
    totals = [sum(freqs[: i + 1]) for i in range(len(freqs))]
    if tuple(p["cum_first"]) + tuple(p["cum_last"]) != tuple(totals):
        reasons.append(f"the column {p['cum_first']} {p['cum_last']} is not {totals}")
    if p["n"] != sum(freqs):
        reasons.append(f"n = {p['n']} is not {sum(freqs)}")
    want = sum(f for f, hi in zip(freqs, highs) if hi <= p["below_at"])
    if p["below_at"] not in highs[:-1] or p["below"] != want:
        reasons.append(f"{p['below']} below {p['below_at']} is not {want}")
    a, b = p["split"]
    mid = [Fraction(lo + hi, 2) for lo, hi in zip(lows, highs)]
    k = Fraction(str(p["k"]))
    if k <= 0 or k % 2:
        reasons.append(f"k = {k} does not split into two whole halves")
    total = sum(f * m for f, m in zip(freqs, mid)) + k / 2 * (mid[a] + mid[b])
    if total / (sum(freqs) + k) != p["mean_given"]:
        reasons.append(f"k = {k} does not give the mean {p['mean_given']}")
    if (mid[a] + mid[b]) / 2 == p["mean_given"]:
        reasons.append("the absentees' average midpoint is the mean: any k fits")
    return reasons
