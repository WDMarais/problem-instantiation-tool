"""In-scope predicate (F1) for ``content.problems.evaporation_cooling_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.evaporation_cooling_explain import (
    SETTINGS,
    evaporation_cooling_explain,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# what each step of the explanation must name, written out again here rather than
# read from the generator's points
_STEPS = (
    ("escape", "energetic"),
    ("average kinetic energy", "lower temperature"),
    ("thermal energy", "warmer"),
)


@in_scope_of(evaporation_cooling_explain)
def evaporation_cooling_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a liquid evaporating from something, which cools; the tutee
    explains why. In scope when the setting is a known one and the memo's three
    points, a mark each, name the escape of the energetic particles, the lower
    average kinetic energy left behind and the flow of thermal energy from the
    warmer thing, in that liquid's words."""
    key = instance.params.get("setting")
    if key not in SETTINGS:
        return [f"no such setting: {key!r}"]
    liquid, _, thing = SETTINGS[key]
    groups = instance.params.get("points") or []
    if len(groups) != 3:
        return [f"three points, a mark each, got {len(groups)} groups"]
    problems = []
    for n, (g, words) in enumerate(zip(groups, _STEPS), 1):
        if g.get("cap") != 1 or len(g.get("points", ())) != 1:
            problems.append(f"point {n} is one point worth one mark, got {g}")
            continue
        text = g["points"][0]
        text = text if isinstance(text, str) else text.get("text", "")
        missing = [w for w in words if w not in text.lower()]
        if missing:
            problems.append(f"point {n} doesn't name {missing}: {text!r}")
    if liquid not in groups[0]["points"][0]:
        problems.append(f"point 1 doesn't name the {liquid}")
    if thing not in str(groups[2]["points"][0]):
        problems.append(f"point 3 doesn't name {thing}")
    return problems
