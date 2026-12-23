"""In-scope predicate (F1) for ``content.problems.isotope_nuclei_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.isotope_nuclei_tap import ROWS, isotope_nuclei_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# the element is fixed by its proton number, so isotopes share it and differ in
# their neutrons; electrons are not in the nucleus. Written again here
_SAME, _DIFFERENT = "protons", "neutrons"
_OFFERED = {"protons", "neutrons", "electrons"}


@in_scope_of(isotope_nuclei_tap)
def isotope_nuclei_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two gaps, the same and the different, each offering the three
    particles. In scope when the order is a known one, each gap offers protons,
    neutrons and electrons, and accepts protons where the sentence says the same
    and neutrons where it says different; one mark for both."""
    key = instance.params.get("order")
    if key not in ROWS:
        return [f"no such order: {key!r}"]
    blanks = instance.params.get("blanks") or []
    if len(blanks) != 2:
        return [f"two gaps, got {len(blanks)}"]
    want = [_SAME, _DIFFERENT] if key == "same_first" else [_DIFFERENT, _SAME]
    problems = []
    for n, (blank, particle) in enumerate(zip(blanks, want), 1):
        if set(blank["options"]) != _OFFERED or len(blank["options"]) != 3:
            problems.append(f"gap {n} offers {blank['options']}")
        if blank.get("multi"):
            problems.append(f"gap {n} takes one particle")
        if list(blank["accepted"]) != [particle]:
            problems.append(f"gap {n} accepts {blank['accepted']}, wants {particle}")
    return problems
