"""In-scope predicate (F1) for ``content.problems.series_to_sigma``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.series_to_sigma import series_to_sigma
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(series_to_sigma)
def series_to_sigma_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a series' first three terms and its last. The tutee tells its type,
    then finds Tₙ and how many terms there are. In scope when the three terms fit
    exactly one of arithmetic and geometric, and stepping on from them reaches the last
    term after at least two more."""
    p = instance.params
    t1, t2, t3 = (sympy.Rational(t) for t in p["terms"])
    last = sympy.Rational(p["last"])
    arithmetic = t2 - t1 == t3 - t2
    geometric = 0 not in (t1, t2, t3) and t2 * t2 == t1 * t3
    if arithmetic == geometric:
        return [f"{t1}; {t2}; {t3} fits {'both types' if arithmetic else 'neither'}"]
    term, count = t3, 3
    while term != last and count < 60:
        term = term + (t2 - t1) if arithmetic else term * t2 / t1
        count += 1
    if term != last:
        return [f"{last} is not a term of {t1}; {t2}; {t3}; ..."]
    return [] if count >= 5 else [f"only {count} terms: the series is written out"]
