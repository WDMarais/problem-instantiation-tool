"""In-scope predicate (F1) for ``content.problems.field_definition_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.field_definition_tap import FIELDS, field_definition_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# which fields each thing feels a force in, at rest: written again here. A
# moving charge feels a magnetic field too, so a charge must not be offered for
# the magnetic one
_FEELS = {
    "charge": {"electric"},
    "magnetic pole": {"magnetic"},
    "mass": {"gravitational"},
    "neutron": {"gravitational"},
    "piece of copper": {"gravitational"},
}
_MOVING_FEELS = {"charge": {"electric", "magnetic"}}


@in_scope_of(field_definition_tap)
def field_definition_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a field's definition with two gaps, what feels the field and
    what it feels. In scope when the field is a known one, the first gap offers
    four known things of which exactly one feels that field even when moving,
    and accepts it, and the second offers four words and accepts only 'force'."""
    field = instance.params.get("field")
    if field not in FIELDS:
        return [f"no such field: {field!r}"]
    blanks = instance.params.get("blanks") or []
    if len(blanks) != 2:
        return [f"two gaps, got {len(blanks)}"]
    what, force = blanks
    problems = []
    unknown = [o for o in what["options"] if o not in _FEELS]
    if unknown:
        return [f"not known here: {unknown}"]
    feels = [o for o in what["options"] if field in _MOVING_FEELS.get(o, _FEELS[o])]
    if len(what["options"]) != 4 or len(set(what["options"])) != 4:
        problems.append(f"four distinct things, got {what['options']}")
    if len(feels) != 1:
        problems.append(f"one thing feels the {field} field, got {feels}")
    if sorted(what["accepted"]) != sorted(feels):
        problems.append(f"gap 1 accepts {what['accepted']}, feels it: {feels}")
    if len(force["options"]) != 4 or "force" not in force["options"]:
        problems.append(f"gap 2 offers {force['options']}")
    if list(force["accepted"]) != ["force"]:
        problems.append(f"gap 2 accepts {force['accepted']}, wants 'force'")
    if what.get("multi") or force.get("multi"):
        problems.append("each gap takes one word")
    return problems
