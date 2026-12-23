"""In-scope predicate (F1) for ``content.problems.component_symbol_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.component_symbol_tap import component_symbol_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance
from render.circuit_symbols import DRAW


@in_scope_of(component_symbol_tap)
def component_symbol_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: one circuit symbol and four component names. The tutee picks
    the name. In scope when the symbol is one that is drawn, the four names are
    distinct components that have symbols, the symbol's own name is among them,
    and it alone is accepted."""
    params = instance.params
    component = params.get("component")
    blanks = params.get("blanks") or []
    if component not in DRAW:
        return [f"no symbol drawn for {component!r}"]
    if len(blanks) != 1:
        return [f"one pick, got {len(blanks)}"]
    blank = blanks[0]
    options = list(blank["options"])
    problems = []
    unknown = [o for o in options if o not in DRAW]
    if unknown:
        problems.append(f"names with no symbol: {unknown}")
    if len(options) != 4 or len(set(options)) != 4:
        problems.append(f"four distinct names, got {options}")
    if component not in options:
        problems.append(f"the drawn {component!r} is not offered")
    if blank.get("multi"):
        problems.append("one pick, not several")
    if list(blank["accepted"]) != [component]:
        problems.append(f"accepts {blank['accepted']}, the symbol is {component!r}")
    return problems
