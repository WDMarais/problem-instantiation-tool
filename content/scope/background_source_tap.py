"""In-scope predicate (F1) for ``content.problems.background_source_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.background_source_tap import background_source_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# whether each thing gives out ionising radiation that adds to the background,
# written again here: the radioactive sources do; the rest give out radio waves,
# microwaves, infrared or nothing ionising
_IONISING = {
    "radon gas in the air": True,
    "rocks and buildings": True,
    "food and drink": True,
    "cosmic rays": True,
    "mobile phones": False,
    "microwave ovens": False,
    "Wi-Fi routers": False,
    "radio masts": False,
    "infrared heaters": False,
    "overhead power lines": False,
}


@in_scope_of(background_source_tap)
def background_source_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: four things to pick one from. The tutee picks the source of
    background radiation. In scope when the four are distinct known things,
    exactly one of them a source of ionising radiation, and that one alone is
    accepted."""
    blanks = instance.params.get("blanks") or []
    if len(blanks) != 1:
        return [f"one pick, got {len(blanks)}"]
    blank = blanks[0]
    options = list(blank["options"])
    unknown = [o for o in options if o not in _IONISING]
    if unknown:
        return [f"not known here: {unknown}"]
    problems = []
    if len(options) != 4 or len(set(options)) != 4:
        problems.append(f"four distinct things, got {options}")
    if blank.get("multi"):
        problems.append("one pick, not several")
    sources = [o for o in options if _IONISING[o]]
    if len(sources) != 1:
        problems.append(f"one source among them, got {sources}")
    if sorted(blank["accepted"]) != sorted(sources):
        problems.append(f"accepts {blank['accepted']}, the source is {sources}")
    return problems
