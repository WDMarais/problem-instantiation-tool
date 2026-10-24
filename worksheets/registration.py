"""
A problem's worksheet entry, declared beside its template:

    @registers(sinusoid_and_tan)
    def template_sinusoid_and_tan(params, detail="full") -> ProblemCard: ...

``worksheets.generate`` imports every topic module under ``worksheets/templates``,
so a decorated template reaches ``PROBLEMS`` (and REGISTRY, TEMPLATES) without an
edit there. One template can serve several problems (stack the decorator, or call
``register`` for a variant such as a ``partial``).
"""

from __future__ import annotations

from typing import Callable

from worksheets.cards import WorksheetEntry


class DuplicateRegistrationError(ValueError):
    """Two worksheet entries claim the same problem id."""


_ENTRIES: dict[str, WorksheetEntry] = {}


def register(problem, template: Callable, *, sequence_fn: Callable | None = None):
    if problem.id in _ENTRIES:
        raise DuplicateRegistrationError(f"{problem.id} is registered twice")
    _ENTRIES[problem.id] = WorksheetEntry(
        problem=problem, template=template, sequence_fn=sequence_fn
    )


def registers(problem, *, sequence_fn: Callable | None = None):
    """Decorator form of ``register``; returns the template unchanged."""

    def deco(template: Callable) -> Callable:
        register(problem, template, sequence_fn=sequence_fn)
        return template

    return deco


def merge_into(entries: dict[str, WorksheetEntry]) -> None:
    """Add every registered entry to ``entries``, refusing an id it already has."""
    clash = sorted(set(entries) & set(_ENTRIES))
    if clash:
        raise DuplicateRegistrationError(f"listed and registered: {', '.join(clash)}")
    entries.update(_ENTRIES)
