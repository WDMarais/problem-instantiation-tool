"""In-scope predicate (F1) for ``content.problems.log_exp_convert``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.log_exp_convert import log_exp_convert
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(log_exp_convert)
def log_exp_convert_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: one equation in two letters, a power or a log. In scope when the base
    is one a log can have, and there are two different letters to tell apart (not e or
    i, which are numbers)."""
    p = instance.params
    reasons = []
    base = sympy.Rational(p["base"])
    if base <= 0 or base == 1:
        reasons.append(f"no log to the base {base}")
    letters = {p["given"], p["wanted"]}
    if len(letters) != 2:
        reasons.append(f"the same letter twice: {p['given']}")
    if letters & {"e", "i"}:
        reasons.append(f"a letter that is also a number: {sorted(letters)}")
    if p["shown"] not in ("power", "log"):
        reasons.append(f"neither form: {p['shown']!r}")
    return reasons
