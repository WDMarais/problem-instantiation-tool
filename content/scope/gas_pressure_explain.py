"""In-scope predicate (F1) for ``content.problems.gas_pressure_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.gas_pressure_explain import SETTINGS, gas_pressure_explain
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# what each of the "any two" points must name, written out again here rather
# than read from the generator's points
_ANY_TWO = (("move", "random"), ("collide",), ("force per unit area",))


@in_scope_of(gas_pressure_explain)
def gas_pressure_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a gas sealed in a container; the tutee explains how it exerts
    a pressure. In scope when the setting is a known one and the memo has any
    two of (the particles move fast at random; they collide with the walls;
    pressure is force per unit area) for two marks, and the force each
    collision exerts on the walls for the third, about that setting's gas and
    walls."""
    key = instance.params.get("setting")
    if key not in SETTINGS:
        return [f"no such setting: {key!r}"]
    gas, _, _, walls = SETTINGS[key]
    groups = instance.params.get("points") or []
    if [(g.get("cap"), len(g.get("points", ()))) for g in groups] != [(2, 3), (1, 1)]:
        return [f"any two of three, then one point of its own; got {groups}"]
    texts = [p if isinstance(p, str) else "" for g in groups for p in g["points"]]
    if not all(texts):
        return ["no point needs another here"]
    problems = []
    for n, (text, words) in enumerate(zip(texts, _ANY_TWO), 1):
        missing = [w for w in words if w not in text.lower()]
        if missing:
            problems.append(f"point {n} doesn't name {missing}: {text!r}")
    force = texts[3].lower()
    if not ("force on" in force and "momentum" in force):
        problems.append(f"the last point isn't the force at the walls: {texts[3]!r}")
    if gas not in texts[0]:
        problems.append(f"point 1 doesn't name the {gas}")
    if walls not in texts[1] or walls not in texts[3]:
        problems.append(f"the collisions aren't with {walls}")
    return problems
