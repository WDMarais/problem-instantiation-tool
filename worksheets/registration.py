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

import inspect
from typing import Callable

from worksheets.cards import WorksheetEntry


class TemplateSignatureError(TypeError):
    """A template cannot take ``conv``, the display conventions a paper of another
    syllabus passes it (worksheets/conventions.py)."""


class DuplicateRegistrationError(ValueError):
    """Two worksheet entries claim the same problem id."""


_ENTRIES: dict[str, WorksheetEntry] = {}


def register(problem, template: Callable, *, sequence_fn: Callable | None = None):
    params = inspect.signature(template).parameters
    if (
        "conv" not in params
        or params["conv"].kind is not inspect.Parameter.KEYWORD_ONLY
    ):
        raise TemplateSignatureError(
            f"{problem.id}: its template must take a keyword-only `conv` "
            "(conv: Conventions = NSC) and print numbers through it"
        )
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
