"""In-scope predicate (F1) for ``content.problems.water_heater_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.water_heater_explain import HEATERS, water_heater_explain
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# per change in the water leaving: the words each point must use, written out
# again here rather than read from the generator. Same power, so the same energy
# each second (ΔE = mcΔθ): hotter water out means a warmer start or less mass to
# share the energy; cooler, the reverse
_WORDS = {
    "hotter": (("warmer", "hotter"), ("lower flow rate", "less water", "bigger")),
    "cooler": (("colder", "cooler"), ("higher flow rate", "more water", "smaller")),
}
# the opposite direction's words, which a point must not use
_WRONG = {
    "hotter": ("colder", "higher flow", "more water"),
    "cooler": ("warmer", "lower flow", "less water"),
}


@in_scope_of(water_heater_explain)
def water_heater_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a water heater at the same power now gives hotter (or cooler)
    water; the tutee suggests one reason. In scope when the heater and direction
    are known ones and the memo offers the two reasons, the inlet temperature and
    the flow rate, each changed the way that makes the water come out as stated,
    as one group of which either earns the mark."""
    problems = []
    if instance.params.get("heater") not in HEATERS:
        problems.append(f"no such heater: {instance.params.get('heater')!r}")
    direction = instance.params.get("direction")
    if direction not in _WORDS:
        return [*problems, f"no such direction: {direction!r}"]
    groups = instance.params.get("points") or []
    if len(groups) != 1:
        return [*problems, f"one 'any one of' group, got {len(groups)} groups"]
    group = groups[0]
    if group.get("cap") != 1:
        problems.append(f"any one of the points, got a cap of {group.get('cap')}")
    texts = [p if isinstance(p, str) else p.get("text", "") for p in group["points"]]
    if len(texts) != 2:
        return [*problems, f"two reasons, got {len(texts)}"]
    for n, (text, words) in enumerate(zip(texts, _WORDS[direction]), 1):
        missing = [w for w in words if w not in text.lower()]
        if missing:
            problems.append(f"point {n} doesn't say {missing}: {text!r}")
        wrong = [w for w in _WRONG[direction] if w in text.lower()]
        if wrong:
            problems.append(f"point {n} runs the wrong way {wrong}: {text!r}")
    return problems
