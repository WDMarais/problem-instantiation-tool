"""In-scope predicates (F1) for the problems in
``content.problems.power_rule_unknowns``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.power_rule_unknowns import power_rule_unknowns
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(power_rule_unknowns)
def power_rule_unknowns_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: y = a x^p + q x^m and its derivative, with p and q unknown.
    The tutee finds p and q. In scope when a is 2 to 5, p 2 to 12, m and q 2 to
    9, all whole numbers, and p differs from m (else y's two terms are one power
    and the derivative cannot tell them apart) — checked independently of the
    generator."""
    params = instance.params
    reasons = []
    for name, lo, hi in (("a", 2, 5), ("p", 2, 12), ("m", 2, 9), ("q", 2, 9)):
        v = params.get(name)
        if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
            reasons.append(f"{name} = {v!r} is not a whole number {lo} to {hi}")
    if not reasons and params["p"] == params["m"]:
        reasons.append(f"p = m = {params['m']}: y's two terms are one power")
    return reasons
