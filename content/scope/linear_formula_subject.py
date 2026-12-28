"""In-scope predicate (F1) for ``content.problems.linear_formula_subject``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.linear_formula_subject import linear_formula_subject
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(linear_formula_subject)
def linear_formula_subject_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: w = at + b. The tutee makes t the subject. In scope when the two
    letters differ and are not e, i, l or o, a is 2 to 9, and b is a nonzero whole
    number at most 9 in size — checked independently of the generator."""
    whole, subject, a, b = (instance.params[k] for k in ("whole", "subject", "a", "b"))
    reasons = []
    for letter in (whole, subject):
        if len(letter) != 1 or not letter.islower() or letter in "eilo":
            reasons.append(f"{letter!r} is not a plain letter")
    if whole == subject:
        reasons.append(f"both letters are {whole}")
    if not isinstance(a, int) or not 2 <= a <= 9:
        reasons.append(f"a = {a} is outside 2 to 9")
    if not isinstance(b, int) or b == 0 or abs(b) > 9:
        reasons.append(f"b = {b} is not a nonzero whole number up to 9")
    return reasons
