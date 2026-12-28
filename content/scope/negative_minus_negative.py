"""In-scope predicate (F1) for ``content.problems.negative_minus_negative``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.negative_minus_negative import negative_minus_negative
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(negative_minus_negative)
def negative_minus_negative_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: −m − (−n). The tutee works it out. In scope when m and n are whole
    numbers from 1 to 20, so both printed numbers are negative
    — checked independently of the generator."""
    sizes = [instance.params[k] for k in "mn"]
    if not all(isinstance(s, int) and 1 <= s <= 20 for s in sizes):
        return [f"{sizes} are not both whole numbers from 1 to 20"]
    return []
