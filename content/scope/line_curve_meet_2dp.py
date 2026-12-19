"""In-scope predicates (F1) for the problems in
``content.problems.line_curve_meet_2dp``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.line_curve_meet_2dp import line_curve_meet_2dp
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(line_curve_meet_2dp)
def line_curve_meet_2dp_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the line y = mx + k and the curve y = x^2 + px + q. The tutee
    finds the two points where they meet, to 2 dp. In scope when m is -3 to 3, k
    and p -5 to 5 and q -9 to 9, all whole numbers, and the line crosses the
    curve twice: x^2 + (p - m)x + (q - k) = 0 has a positive discriminant —
    checked independently of the generator."""
    params = instance.params
    reasons = []
    for name, lo, hi in (("m", -3, 3), ("k", -5, 5), ("p", -5, 5), ("q", -9, 9)):
        v = params.get(name)
        if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
            reasons.append(f"{name} = {v!r} is not a whole number {lo} to {hi}")
    if reasons:
        return reasons
    m, k, p, q = (params[n] for n in ("m", "k", "p", "q"))
    if (p - m) ** 2 - 4 * (q - k) <= 0:
        reasons.append("the line does not cross the curve at two points")
    return reasons
