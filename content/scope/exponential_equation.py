"""In-scope predicates (F1) for the problems in
``content.problems.exponential_equation``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.exponential_equation import (
    exponential_equation,
    exponential_equation_split,
)
from content.scope import in_scope_of
from content.scope._shared import _integer_roots
from problem_instantiation_tool.schemas import ProblemInstance

# ── exponents & surds family (ladder 10) ─────────────────────────────────────────
#
# Of the three archetypes only exponential_equation carries F1 surface. The two
# "simplify" drills are forward reductions: the rejection loops size the answer into an
# exam band (cosmetic, per the no-cosmetic-range rule) and pick a clean coefficient — no
# draw makes "simplify this expression" ill-posed, and symbolic_equality grades whatever
# the reduction yields. exponential_equation is the value-plus-reason / subset-guard
# shape (the exponential twin of surd_equation): the assessed skill is the u > 0
# rejection and the log_k back-substitution, so a leak is a stored valid-set that keeps
# a non-positive u, or an x-root that isn't log_k of a kept power. Re-derive all three
# sets from the presented base and coefficients.


# the split variant stores base / b_coef / c_coef with the same meaning — the
# equation *after* the exponent is split — so the same predicate re-derives it
@in_scope_of(exponential_equation, exponential_equation_split)
def exponential_equation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: k^(2x) + b·k^x + c = 0. Substitute u = k^x → u² + b·u + c = 0.
    Re-solve for the candidate u-roots from the shown b, c; independently reject u ≤ 0
    (k^x > 0 for all real x); and back-substitute x = log_k(u), which must be a clean
    non-negative integer (u a power of k). Cross-check the stored candidate / valid /
    x-root sets."""
    p = instance.params
    k, b, c = p["base"], p["b_coef"], p["c_coef"]
    reasons: list[str] = []
    roots, bad = _integer_roots(1, b, c)
    if bad:
        reasons.append(bad.replace("roots", "candidate u-values"))
        return reasons
    cands = frozenset(roots)
    if len(cands) < 2:
        reasons.append("candidate u-values are not distinct")
    valid = frozenset({u for u in cands if u > 0})
    if not valid:
        reasons.append(
            "no candidate u is positive: k^x > 0 leaves an empty solution set"
        )
    x_roots: set[int] = set()
    for u in valid:
        m, v = 0, 1
        while v < u:
            v *= k
            m += 1
        if v != u:
            reasons.append(
                f"valid u={u} is not a power of {k}: x = log_{k}(u) non-integer"
            )
        else:
            x_roots.add(m)
    if cands != p["candidate_u"]:
        reasons.append(f"stored candidates {set(p['candidate_u'])} ≠ {set(cands)}")
    if valid != p["valid_u"]:
        reasons.append(f"stored valid {set(p['valid_u'])} ≠ {set(valid)}")
    if frozenset(x_roots) != p["x_roots"]:
        reasons.append(f"stored x-roots {set(p['x_roots'])} ≠ {x_roots}")
    return reasons
