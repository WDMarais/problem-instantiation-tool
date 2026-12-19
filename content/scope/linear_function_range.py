"""In-scope predicates (F1) for the problems in
``content.problems.linear_function_range``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.linear_function_range import linear_function_range
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(linear_function_range)
def linear_function_range_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = ax + b and a domain of three values. The tutee lists the
    range. In scope when a is a nonzero integer in [-9, 9] (a constant f is not the
    source's linear function), b an integer in [-10, 10] and the domain three
    distinct integers in [-5, 5] — checked independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    a, b, domain = p["a"], p["b"], p["domain"]
    if not (isinstance(a, int) and isinstance(b, int)):
        reasons.append(f"a = {a!r}, b = {b!r} are not integers")
        return reasons
    if a == 0:
        reasons.append("a is 0, so f is constant")
    elif not -9 <= a <= 9:
        reasons.append(f"a = {a} outside [-9, 9]")
    if not -10 <= b <= 10:
        reasons.append(f"b = {b} outside [-10, 10]")
    if len(domain) != 3 or len(set(domain)) != 3:
        reasons.append(f"domain {domain!r} is not three distinct values")
    if not all(isinstance(x, int) and -5 <= x <= 5 for x in domain):
        reasons.append(f"domain {domain!r} has a value outside the integers -5..5")
    return reasons
