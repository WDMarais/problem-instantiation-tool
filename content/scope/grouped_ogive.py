"""In-scope predicates (F1) for the problems in
``content.problems.grouped_ogive``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.grouped_ogive import grouped_ogive
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(grouped_ogive)
def grouped_ogive_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: classes of width 10 and their frequencies. The tutee names the
    modal class, sums the cumulative column, draws the ogive and reads the median
    at n/2. In scope when the classes are 10 wide inside 0–100, every frequency
    is a positive whole number (so the ogive rises across every class) and one
    class has the largest frequency."""
    p = instance.params
    bounds, freqs = p["bounds"], p["freqs"]
    reasons: list[str] = []
    if bounds[0] < 0 or bounds[-1] > 100:
        reasons.append(f"classes run {bounds[0]}–{bounds[-1]}, outside 0–100")
    if any(b - a != 10 for a, b in zip(bounds, bounds[1:])):
        reasons.append("the classes are not all 10 wide")
    if any(not isinstance(f, int) or f < 1 for f in freqs):
        reasons.append(f"a frequency in {freqs} is not a positive whole number")
    elif freqs.count(max(freqs)) != 1:
        reasons.append(f"two classes share the largest frequency {max(freqs)}")
    return reasons
