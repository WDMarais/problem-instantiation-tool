"""In-scope predicates (F1) for the problems in
``content.problems.grouped_mean_estimate``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.grouped_mean_estimate import grouped_mean_estimate
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(grouped_mean_estimate)
def grouped_mean_estimate_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the heights of 100 students in four classes, with their
    frequencies. The tutee estimates the mean from the classes' mid-values. In
    scope when the five boundaries are whole centimetres, rising, the first 90 to
    140 in tens, the last at most 200 and each width 5 to 50 in fives, and the
    four frequencies are positive whole numbers summing to 100 — checked
    independently of the generator."""
    p = instance.params
    bounds, freqs = p.get("bounds"), p.get("freqs")
    reasons = []
    if not isinstance(bounds, list) or len(bounds) != 5:
        return [f"bounds = {bounds!r} is not five boundaries"]
    if not isinstance(freqs, list) or len(freqs) != 4:
        return [f"freqs = {freqs!r} is not four frequencies"]
    if any(not isinstance(b, int) or isinstance(b, bool) for b in bounds):
        return [f"bounds = {bounds!r} are not all whole numbers"]
    if bounds[0] not in range(90, 141, 10):
        reasons.append(f"first boundary {bounds[0]} not 90 to 140 in tens")
    if bounds[-1] > 200:
        reasons.append(f"last boundary {bounds[-1]} above 200 cm")
    for lo, hi in zip(bounds, bounds[1:]):
        if hi - lo not in range(5, 51, 5):
            reasons.append(f"class {lo} to {hi}: width not 5 to 50 in fives")
    if any(not isinstance(f, int) or isinstance(f, bool) or f < 1 for f in freqs):
        reasons.append(f"freqs = {freqs!r} are not all positive whole numbers")
    elif sum(freqs) != 100:
        reasons.append(f"frequencies sum to {sum(freqs)}, not 100")
    return reasons
