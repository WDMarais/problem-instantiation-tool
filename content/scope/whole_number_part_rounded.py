"""In-scope predicate (F1) for ``content.problems.whole_number_part_rounded``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.whole_number_part_rounded import whole_number_part_rounded
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(whole_number_part_rounded)
def whole_number_part_rounded_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a total, a part of it and a place to round to. The tutee gives the
    rest, the part in words and the part to the nearest 10, 100 or 1000. In scope
    when the total is a whole number of thousands from 12 000 to 50 000 and the part a
    five-digit whole number below it, so there is something left
    — checked independently of the generator."""
    p = instance.params
    total, part, place = p["total"], p["part"], p["place"]
    if not all(isinstance(v, int) for v in (total, part, place)):
        return [f"{total!r}, {part!r}, {place!r}: not all whole numbers"]
    reasons = []
    if total % 1000 or not 12_000 <= total <= 50_000:
        reasons.append(f"total {total} is not thousands from 12 000 to 50 000")
    if len(str(part)) != 5 or part == 10_000:
        reasons.append(f"part {part} is not a five-digit number above 10 000")
    if part >= total:
        reasons.append(f"part {part} leaves nothing of {total}")
    if place not in (10, 100, 1000):
        reasons.append(f"place {place} is not 10, 100 or 1000")
    return reasons
