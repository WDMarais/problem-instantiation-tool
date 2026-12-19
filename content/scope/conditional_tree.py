"""In-scope predicates (F1) for the problems in
``content.problems.conditional_tree``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.conditional_tree import conditional_tree
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(conditional_tree)
def conditional_tree_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three percentages — a first event, and a second event after it
    happens and after it does not. The tutee draws the tree and adds the two paths
    to one outcome. In scope when every percentage is a whole number strictly
    between 0 and 100 (each branch can happen) and the outcome asked is the second
    event or its complement — checked independently of the generator."""
    g = instance.params
    reasons = []
    for key in ("p_pct", "q1_pct", "q2_pct"):
        v = g.get(key)
        if not isinstance(v, int) or not 0 < v < 100:
            reasons.append(f"{key} = {v!r} is not a whole percentage in 1..99")
    if g.get("ask") not in ("yes", "not"):
        ask = g.get("ask")
        reasons.append(f"ask = {ask!r} is neither the event nor its complement")
    return reasons
