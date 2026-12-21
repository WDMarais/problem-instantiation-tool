"""In-scope predicate (F1) for ``content.problems.principal_focus_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.principal_focus_explain import principal_focus_explain
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


def _text(point) -> str:
    return point if isinstance(point, str) else point.get("text", "")


@in_scope_of(principal_focus_explain)
def principal_focus_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: define the principal focus of a converging lens. In scope when
    the lens is the source's converging one and the memo has two points, a mark
    each: the rays converge to a point after the lens, and (counting only with
    that) they are the rays parallel to the principal axis."""
    if instance.params.get("lens") != "converging":
        return [f"the source's lens is converging, got {instance.params.get('lens')!r}"]
    groups = instance.params.get("points") or []
    if len(groups) != 2 or any(
        g.get("cap") != 1 or len(g.get("points", ())) != 1 for g in groups
    ):
        return [f"two points, a mark each, got {groups}"]
    meet, which = groups[0]["points"][0], groups[1]["points"][0]
    problems = []
    words = {w.strip(".,()") for w in _text(meet).lower().split()}
    if not {"converge", "point"} <= words:
        problems.append(f"point 1 doesn't say the rays converge to a point: {meet!r}")
    if "parallel to the principal axis" not in _text(which):
        problems.append(f"point 2 doesn't say which rays: {which!r}")
    if not isinstance(which, dict) or which.get("needs") != 0:
        problems.append("point 2 must count only with point 1")
    if isinstance(meet, dict) and meet.get("needs") is not None:
        problems.append("point 1 stands on its own")
    return problems
