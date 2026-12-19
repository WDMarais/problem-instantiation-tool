"""In-scope predicates (F1) for the problems in
``content.problems.monomial_quotient_indices``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.monomial_quotient_indices import monomial_quotient_indices
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(monomial_quotient_indices)
def monomial_quotient_indices_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (x^a y^b) ÷ (x^c y^d) in two different letters. The tutee
    simplifies it. In scope when the indices are integers, a and b are 2 to 9, one of
    c and d is -1 to -5 and the other is 1 to one less than the index above it (the
    source's configuration) — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    first, second = p["letters"]
    if first == second:
        reasons.append(f"both letters are {first!r}")
    indices = [*p["top"], *p["below"]]
    if not all(isinstance(i, int) for i in indices):
        reasons.append(f"indices {indices!r} are not all integers")
        return reasons
    for i in p["top"]:
        if not 2 <= i <= 9:
            reasons.append(f"index {i} on top outside [2, 9]")
    negatives = [i for i in p["below"] if i < 0]
    if len(negatives) != 1:
        reasons.append(f"{len(negatives)} negative indices below, not 1")
    elif not -5 <= negatives[0] <= -1:
        reasons.append(f"negative index {negatives[0]} outside [-5, -1]")
    for a, c in zip(p["top"], p["below"], strict=True):
        if c >= 0 and not 1 <= c < a:
            reasons.append(f"index {c} below is not 1 to one less than {a} above")
    return reasons
