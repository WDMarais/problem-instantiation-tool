"""In-scope predicate (F1) for ``content.problems.vector_quantity_pick``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.vector_quantity_pick import vector_quantity_pick
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# whether each quantity on the 0625 syllabus's lists has a direction, written out
# again here rather than read from the generator's lists
_HAS_DIRECTION = {
    "acceleration": True,
    "distance": False,
    "electric field strength": True,
    "energy": False,
    "force": True,
    "gravitational field strength": True,
    "mass": False,
    "momentum": True,
    "speed": False,
    "temperature": False,
    "time": False,
    "velocity": True,
    "weight": True,
}


@in_scope_of(vector_quantity_pick)
def vector_quantity_pick_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: one list of quantities to pick from. The tutee picks every
    vector. In scope when the list is six distinct syllabus quantities, three of
    them vectors, and exactly those are accepted, checked independently of the
    generator."""
    blanks = instance.params.get("blanks") or []
    if len(blanks) != 1:
        return [f"one list to pick from, got {len(blanks)}"]
    blank = blanks[0]
    options, accepted = list(blank["options"]), set(blank["accepted"])
    problems = []
    if not blank.get("multi"):
        problems.append("the list takes one pick, not every vector")
    if len(options) != 6 or len(set(options)) != 6:
        problems.append(f"six distinct quantities, got {options}")
    unknown = [o for o in options if o not in _HAS_DIRECTION]
    if unknown:
        problems.append(f"not on the syllabus's lists: {unknown}")
        return problems
    vectors = {o for o in options if _HAS_DIRECTION[o]}
    if len(vectors) != 3:
        problems.append(f"three vectors of six, as the source, got {sorted(vectors)}")
    if accepted != vectors:
        problems.append(
            f"accepts {sorted(accepted)}, the vectors are {sorted(vectors)}"
        )
    return problems
