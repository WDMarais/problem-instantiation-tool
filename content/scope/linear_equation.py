"""In-scope predicates (F1) for the problems in
``content.problems.linear_equation``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.linear_equation import problem as linear_add_pos
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# ── linear-equation family (ladder 1) ───────────────────────────────────────────
#
# Each predicate re-solves the *presented* equation independently of how the generator
# built it, then checks the answer is integer-or-clean-rational, non-degenerate, and in
# the intended teaching band. A naive generator's leak is exactly a non-integer /
# out-of-band / degenerate solution — read off the shown coefficients.

_LINEAR_ADD_A_RANGE = (1, 15)  # linear_add_pos: a is a positive constant in [1, 15]
_LINEAR_ADD_X_BOUND = 10  # ... solution x = b − a lands in [−10, 10]


@in_scope_of(linear_add_pos)
def linear_add_pos_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: x + a = b. Read a, b only; the answer is x = b − a."""
    p = instance.params
    a, b = p["a"], p["b"]
    reasons: list[str] = []
    a_lo, a_hi = _LINEAR_ADD_A_RANGE
    if not (a_lo <= a <= a_hi):
        reasons.append(f"a={a} outside positive-constant band [{a_lo}, {a_hi}]")
    x = b - a
    if abs(x) > _LINEAR_ADD_X_BOUND:
        reasons.append(f"solution x={x} exceeds magnitude bound {_LINEAR_ADD_X_BOUND}")
    return reasons
