"""In-scope predicate (F1) for ``content.problems.light_year_define_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.light_year_define_explain import light_year_define_explain
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(light_year_define_explain)
def light_year_define_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: define a light-year in words. In scope when the memo's one
    point, for the one mark, says it is the distance light travels in one year,
    a distance and not a time, in words rather than as a number."""
    groups = instance.params.get("points") or []
    if len(groups) != 1 or groups[0].get("cap") != 1:
        return [f"one group for the one mark, got {groups}"]
    points = groups[0].get("points", [])
    if len(points) != 1 or not isinstance(points[0], str):
        return [f"one point standing on its own, got {points}"]
    text = points[0].lower()
    problems = [
        f"the point doesn't say {w!r}: {points[0]!r}"
        for w in ("distance", "light travels", "one year")
        if w not in text
    ]
    if "time" in text.split() or any(c.isdigit() for c in text):
        problems.append("a light-year is a distance, defined in words")
    return problems
