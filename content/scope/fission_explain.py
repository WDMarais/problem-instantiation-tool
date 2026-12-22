"""In-scope predicate (F1) for ``content.problems.fission_explain``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.fission_explain import FUELS, fission_explain
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each stage of fission, as its point must name it, written out again here
# rather than read from the generator: capture, splitting, energy
_STAGES = (
    ("neutron", "absorbed", "nucleus"),
    ("splits", "smaller nuclei"),
    ("energy", "released"),
)


@in_scope_of(fission_explain)
def fission_explain_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: heavy nuclei of a named fuel undergo fission in a power
    station; the tutee describes the process. In scope when the fuel is a known
    one and the memo offers the three stages, a neutron absorbed by a nucleus of
    that fuel, the split into smaller nuclei and the energy released, each
    standing on its own for a mark."""
    key = instance.params.get("fuel")
    if key not in FUELS:
        return [f"no such fuel: {key!r}"]
    groups = instance.params.get("points") or []
    if len(groups) != 1 or groups[0].get("cap") != 3:
        return [f"one group of three marks, got {groups}"]
    points = groups[0].get("points", [])
    if len(points) != 3 or not all(isinstance(p, str) for p in points):
        return [f"three points standing on their own, got {points}"]
    problems = []
    for n, (text, words) in enumerate(zip(points, _STAGES), 1):
        missing = [w for w in words if w not in text.lower()]
        if missing:
            problems.append(f"point {n} doesn't say {missing}: {text!r}")
    if FUELS[key] not in points[0]:
        problems.append(f"the capture point doesn't name {FUELS[key]}")
    return problems
