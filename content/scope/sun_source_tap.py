"""In-scope predicate (F1) for ``content.problems.sun_source_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.sun_source_tap import ASKS, sun_source_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# where each resource's energy comes from, written again here: the Earth's hot
# interior, the nucleus, the Moon's pull, or the Sun (directly, through the
# weather and the water cycle, or stored by living things)
_FROM = {
    "geothermal": "the Earth's interior",
    "nuclear fuel": "nuclei",
    "tides": "the Moon",
    "wind": "the Sun",
    "waves": "the Sun",
    "hydroelectric (water behind a dam)": "the Sun",
    "fossil fuels": "the Sun",
    "biofuels": "the Sun",
    "solar cells": "the Sun",
}


@in_scope_of(sun_source_tap)
def sun_source_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a question on the Sun as a resource's source, and four
    resources to pick one from. In scope when the question is a known one, the
    four are distinct known resources, exactly one of them answers the question,
    and that one alone is accepted."""
    key = instance.params.get("ask")
    if key not in ASKS:
        return [f"no such question: {key!r}"]
    blanks = instance.params.get("blanks") or []
    if len(blanks) != 1:
        return [f"one pick, got {len(blanks)}"]
    blank = blanks[0]
    options = list(blank["options"])
    unknown = [o for o in options if o not in _FROM]
    if unknown:
        return [f"not known here: {unknown}"]
    problems = []
    if len(options) != 4 or len(set(options)) != 4:
        problems.append(f"four distinct resources, got {options}")
    if blank.get("multi"):
        problems.append("one pick, not several")
    want_sun = key == "sun"
    fits = [o for o in options if (_FROM[o] == "the Sun") == want_sun]
    if len(fits) != 1:
        problems.append(f"one resource answers it, got {fits}")
    if sorted(blank["accepted"]) != sorted(fits):
        problems.append(f"accepts {blank['accepted']}, the answer is {fits}")
    return problems
