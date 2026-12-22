"""In-scope predicate (F1) for ``content.problems.impact_time_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.impact_time_explain import SETTINGS, impact_time_explain
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# what each point must name, written out again here rather than read from the
# generator's points
_STEPS = (
    ("longer",),
    ("change of momentum", "same"),
    ("divided by the time", "smaller"),
)


def _text(point) -> str:
    return point if isinstance(point, str) else point.get("text", "")


@in_scope_of(impact_time_explain)
def impact_time_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: something that makes a moving body take longer to stop; the
    tutee explains, with force, momentum and time, why the force is smaller. In
    scope when the setting is a known one and the memo's three points, a mark
    each, say the time is longer, the change of momentum is the same, and so the
    force (counting only with the same change of momentum) is smaller, about that
    setting's body."""
    key = instance.params.get("setting")
    if key not in SETTINGS:
        return [f"no such setting: {key!r}"]
    _, cushion, stopper, on = SETTINGS[key]
    groups = instance.params.get("points") or []
    if len(groups) != 3 or any(
        g.get("cap") != 1 or len(g.get("points", ())) != 1 for g in groups
    ):
        return [f"three points, a mark each, got {groups}"]
    points = [g["points"][0] for g in groups]
    texts = [_text(p) for p in points]
    problems = []
    for n, (text, words) in enumerate(zip(texts, _STEPS), 1):
        missing = [w for w in words if w not in text.lower()]
        if missing:
            problems.append(f"point {n} doesn't name {missing}: {text!r}")
    if cushion not in texts[0].lower() or stopper not in texts[0]:
        problems.append("point 1 doesn't name this setting's cushion and body")
    if stopper not in texts[1]:
        problems.append(f"point 2 doesn't name {stopper}")
    if on not in texts[2]:
        problems.append(f"point 3 doesn't say where the force is: {on}")
    needs = [None if isinstance(p, str) else p.get("needs") for p in points]
    if needs != [None, None, 1]:
        problems.append(f"only the force point needs the momentum one, got {needs}")
    return problems
