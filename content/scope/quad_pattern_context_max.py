"""In-scope predicates (F1) for the problems in
``content.problems.quad_pattern_context_max``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.quad_pattern_context_max import quad_pattern_context_max
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(quad_pattern_context_max)
def quad_pattern_context_max_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the first three values of a quantity said to form a quadratic
    pattern, a step p, and Tₙ to show. The tutee carries the differences on to p,
    shows Tₙ, finds the maximum and when the i-th value comes round again. In
    scope when the three values fit the printed Tₙ, the pattern has a maximum
    (a < 0) reached at a whole step after the table, the first value is positive
    (a depth or a count), p lies past the table and the i-th value recurs —
    checked independently of the generator, by listing the terms."""
    p = instance.params
    a, b, c = p["a"], p["b"], p["c"]
    terms = [a * n * n + b * n + c for n in range(1, 400)]
    if terms[:3] != list(p["terms"]):
        return [f"T_n does not give the printed {p['terms']}"]
    reasons: list[str] = []
    if a >= 0:
        return [f"a = {a}: the pattern has no maximum"]
    top = max(terms)
    at = [n for n, t in enumerate(terms, start=1) if t == top]
    if len(at) != 1:
        reasons.append(f"the maximum {top} is reached at steps {at}, not one")
    elif at[0] <= 3:
        reasons.append(f"the maximum is at step {at[0]}, within the table")
    if terms[0] <= 0:
        reasons.append(f"the first value {terms[0]} is not positive")
    if p["p"] <= 3:
        reasons.append(f"step {p['p']} is printed in the table")
    value = terms[p["i"] - 1]
    later = [n for n, t in enumerate(terms, start=1) if t == value and n > p["i"]]
    if len(later) != 1:
        reasons.append(f"the value {value} comes round {len(later)} more times")
    want = {"next": terms[p["p"] - 1], "n_max": at[0], "max": top}
    if later:
        want["again"] = later[0]
    for key, w in want.items():
        if p[key] != w:
            reasons.append(f"stored {key} = {p[key]} ≠ {w}")
    return reasons
