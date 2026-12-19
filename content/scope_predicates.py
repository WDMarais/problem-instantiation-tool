"""
Every in-scope predicate (F1), registered: imports each ``content/scope/<family>.py``
so their ``@in_scope_of`` fill ``PREDICATES`` and ``PROBLEMS``.

The predicates themselves live one module per family in ``content/scope/``; see
its ``__init__`` for what a predicate is. Nothing is listed by hand here: a new
family module is found by name, like the template modules in
``worksheets/generate.py``.
"""

from __future__ import annotations

import importlib
import pkgutil

import content.scope
from content.scope import PREDICATES, PROBLEMS, DuplicatePredicateError, in_scope_of

for _family in pkgutil.iter_modules(content.scope.__path__):
    if not _family.name.startswith("_"):
        importlib.import_module(f"content.scope.{_family.name}")

__all__ = ["PREDICATES", "PROBLEMS", "DuplicatePredicateError", "in_scope_of"]
