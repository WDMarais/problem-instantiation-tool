"""In-scope predicates (F1) for the problems in
``content.problems.surd_equation``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.surd_equation import surd_equation
from content.scope import in_scope_of
from content.scope._shared import _integer_roots
from problem_instantiation_tool.schemas import ProblemInstance

_SURD_ROOT_BOUND = 6  # surd_equation draws candidate roots p, q in [−6, 6]


@in_scope_of(surd_equation)
def surd_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: √(ax+b) = sx+c. Re-derive the squared quadratic x²+(2sc−a)x+(c²−b)=0,
    solve for the candidate roots, and independently reject where sx+c < 0. Cross-check
    the stored candidate and valid sets."""
    p = instance.params
    a, b, c, s = p["a"], p["b"], p["c"], p["s"]
    reasons: list[str] = []
    if a == 0:
        reasons.append("a = 0: √(constant) = line is degenerate, not a surd equation")
        return reasons
    roots, bad = _integer_roots(1, 2 * s * c - a, c * c - b)
    if bad:
        reasons.append(bad.replace("roots", "candidate roots"))
        return reasons
    cands = frozenset(roots)
    if len(cands) < 2:
        reasons.append("candidate roots are not distinct")
    for t in cands:
        if abs(t) > _SURD_ROOT_BOUND:
            reasons.append(f"candidate root {t} exceeds band {_SURD_ROOT_BOUND}")
    valid = frozenset({t for t in cands if s * t + c >= 0})
    if not valid:
        reasons.append("no candidate survives the sx+c ≥ 0 check: empty solution set")
    if cands != p["candidate_roots"]:
        reasons.append(f"stored candidates {set(p['candidate_roots'])} ≠ {set(cands)}")
    if valid != p["valid_roots"]:
        reasons.append(f"stored valid {set(p['valid_roots'])} ≠ {set(valid)}")
    return reasons
