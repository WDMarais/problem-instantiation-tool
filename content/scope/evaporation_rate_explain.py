"""In-scope predicate (F1) for ``content.problems.evaporation_rate_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.evaporation_rate_explain import (
    SETTINGS,
    evaporation_rate_explain,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each factor, as its point must name it, written out again here rather than read
# from the generator's points; each one names the direction that speeds drying
_FACTORS = (
    ("higher temperature",),
    ("larger surface area",),
    ("more air moving",),
    ("drier air", "humidity"),
)


@in_scope_of(evaporation_rate_explain)
def evaporation_rate_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: something wet drying in air; the tutee states two changes that
    would dry it faster. In scope when the setting is a known one and the memo
    offers the four factors, each in the direction that speeds evaporation, as one
    group of which any two earn the two marks."""
    key = instance.params.get("setting")
    if key not in SETTINGS:
        return [f"no such setting: {key!r}"]
    groups = instance.params.get("points") or []
    if len(groups) != 1:
        return [f"one 'any two of' group, got {len(groups)} groups"]
    group = groups[0]
    if group.get("cap") != 2:
        return [f"any two of the points, got a cap of {group.get('cap')}"]
    texts = [p if isinstance(p, str) else p.get("text", "") for p in group["points"]]
    if len(texts) != len(_FACTORS):
        return [f"{len(_FACTORS)} factors, got {len(texts)}"]
    problems = []
    for n, (text, words) in enumerate(zip(texts, _FACTORS), 1):
        missing = [w for w in words if w not in text.lower()]
        if missing:
            problems.append(f"point {n} doesn't name {missing}: {text!r}")
    if SETTINGS[key][2] not in texts[1]:
        problems.append("the surface-area point doesn't say how, for this setting")
    return problems
