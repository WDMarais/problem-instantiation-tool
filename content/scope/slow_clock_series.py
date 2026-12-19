"""In-scope predicates (F1) for the problems in
``content.problems.slow_clock_series``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.slow_clock_series import slow_clock_series
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(slow_clock_series)
def slow_clock_series_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the start and end times on clock A, the interval b, the fraction
    f clock B moves in the first interval and the ratio r after it, and a later
    time T. The tutee counts the intervals, sums the geometric series, rounds to
    the nearest minute, then compares T with S∞. In scope when the intervals fit
    the time exactly, the hand slows (0 < r < 1), a = f·b has one decimal place at
    most, Sₙ is not near enough a half minute to make the rounding a judgement
    call, and T is past the rounded time and not on S∞ itself."""
    p = instance.params

    def minutes(t: str) -> int:
        h, m = t.split(":")
        return 60 * int(h) + int(m)

    reasons: list[str] = []
    b, f, r = p["b"], sympy.Rational(p["f"]), sympy.Rational(p["r"])
    start = minutes(p["start"])
    d = minutes(p["end"]) - start
    if d <= 0 or d % b:
        reasons.append(f"{d} minutes is not a whole number of {b}-minute intervals")
        return reasons
    if not 0 < r < 1:
        reasons.append(f"r = {r}: the hand does not slow, no S∞")
        return reasons
    a = f * b
    if not (10 * a).is_integer:
        reasons.append(f"a = {a} has more than one decimal place")
    n = d // b
    s_n = a * (1 - r**n) / (1 - r)
    if abs(s_n - sympy.floor(s_n) - sympy.Rational(1, 2)) < sympy.Rational(1, 20):
        reasons.append(f"S_{n} = {float(s_n):.3f} is too near a half minute to round")
    k = minutes(p["target"]) - start
    if k <= sympy.floor(s_n + sympy.Rational(1, 2)):
        reasons.append(f"T is {k} minutes on, not past the time clock B shows")
    if k == a / (1 - r):
        reasons.append(f"T is on S∞ = {k}, the limit the clock never reaches")
    return reasons
