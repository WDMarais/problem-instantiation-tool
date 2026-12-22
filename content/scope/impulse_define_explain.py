"""In-scope predicate (F1) for ``content.problems.impulse_define_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.impulse_define_explain import impulse_define_explain
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(impulse_define_explain)
def impulse_define_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: define impulse in words. In scope when the memo offers, as one
    group of which any one earns the mark, force × the time it acts and the
    change of momentum, each standing on its own and in words, not symbols."""
    groups = instance.params.get("points") or []
    if len(groups) != 1 or groups[0].get("cap") != 1:
        return [f"one 'any one of' group, got {groups}"]
    points = groups[0].get("points", [])
    if len(points) != 2 or not all(isinstance(p, str) for p in points):
        return [f"two points standing on their own, got {points}"]
    ft, dp = (p.lower() for p in points)
    problems = []
    if not ("force" in ft and "multiplied by the time" in ft and "acts" in ft):
        problems.append(f"point 1 isn't force × the time it acts: {points[0]!r}")
    if "change of momentum" not in dp:
        problems.append(f"point 2 isn't the change of momentum: {points[1]!r}")
    if any(c in "".join(points) for c in "×=Δ"):
        problems.append("the definition is asked in words, not symbols")
    return problems
