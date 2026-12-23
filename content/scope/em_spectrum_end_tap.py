"""In-scope predicate (F1) for ``content.problems.em_spectrum_end_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.em_spectrum_end_tap import ENDS, em_spectrum_end_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# a typical frequency for each region, in Hz, written again here rather than
# read from the generator's order; the wavelength is c / f
_FREQUENCY = {
    "radio waves": 1e6,
    "microwaves": 1e10,
    "infrared": 1e13,
    "visible light": 5e14,
    "ultraviolet": 1e16,
    "X-rays": 1e18,
    "gamma rays": 1e20,
}
_C = 3.0e8


def _answer(end: str) -> str:
    """The region at the end the question names, from the physics."""
    measure = {
        region: f if end.endswith("frequency") else _C / f
        for region, f in _FREQUENCY.items()
    }
    pick = min if end.startswith(("lowest", "shortest")) else max
    return pick(measure, key=measure.__getitem__)


@in_scope_of(em_spectrum_end_tap)
def em_spectrum_end_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a question naming one end of the electromagnetic spectrum and
    the seven regions to pick from. The tutee picks the region. In scope when the
    end is a known one, the seven regions are offered once each, and only the
    region at that end is accepted, checked from the regions' frequencies."""
    key = instance.params.get("end")
    if key not in ENDS:
        return [f"no such end: {key!r}"]
    blanks = instance.params.get("blanks") or []
    if len(blanks) != 1:
        return [f"one pick, got {len(blanks)}"]
    blank = blanks[0]
    problems = []
    if blank.get("multi"):
        problems.append("one region, not several")
    if sorted(blank["options"]) != sorted(_FREQUENCY):
        problems.append(f"the seven regions once each, got {blank['options']}")
    want = _answer(ENDS[key][0])
    if list(blank["accepted"]) != [want]:
        problems.append(f"accepts {blank['accepted']}, the region is {want!r}")
    return problems
