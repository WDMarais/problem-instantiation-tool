"""In-scope predicates (F1) for the problems in
``content.problems.probability_venn``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.probability_venn import (
    prob_count_intersection,
    prob_venn_intersection,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# ── probability Venn "find the intersection" family (ladder 5) ───────────────────
#
# Both are solve-for-unknown: the tutee recovers the intersection from the other three
# quantities via inclusion–exclusion. The F1 surface is *Venn consistency* — the
# recovered intersection must be a legal region (0 < it ≤ min of the two sets, and the
# union ≤ the whole). A naive draw leaks an impossible Venn (a union too small, counts
# exceeding the total); the predicate re-derives the intersection and rejects it.


@in_scope_of(prob_venn_intersection)
def prob_venn_intersection_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: P(A), P(B), P(A∪B). The tutee solves P(A∩B) = P(A)+P(B)−P(A∪B).
    In scope when that intersection is a legal probability consistent with a Venn
    diagram: 0 < P(A∩B) ≤ min(P(A), P(B)), each value in [0, 1], and P(A∪B) ≤ 1."""
    p = instance.params
    pa, pb, paub = p["p_a"], p["p_b"], p["p_aub"]
    reasons: list[str] = []
    for name, v in (("P(A)", pa), ("P(B)", pb), ("P(A∪B)", paub)):
        if not (0 <= v <= 1):
            reasons.append(f"{name} = {v} is not a probability in [0, 1]")
    if paub > 1:
        reasons.append(f"P(A∪B) = {paub} exceeds 1")
    p_ab = pa + pb - paub
    if p_ab <= 0:
        reasons.append(f"P(A∩B) = {p_ab} ≤ 0: events disjoint or Venn inconsistent")
    if p_ab > min(pa, pb):
        reasons.append(
            f"P(A∩B) = {p_ab} exceeds min(P(A), P(B)) = {min(pa, pb)}: impossible Venn"
        )
    return reasons


@in_scope_of(prob_count_intersection)
def prob_count_intersection_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: n(A), n(B), n(neither), n(total). The tutee solves
    n(A∩B) = n(A) + n(B) + n(neither) − n(total). In scope when that count is a legal
    Venn region: 0 ≤ n(A∩B) ≤ min(n(A), n(B)), and no single count exceeds the total."""
    p = instance.params
    nt, na, nb, nn = p["n_total"], p["n_a"], p["n_b"], p["n_neither"]
    reasons: list[str] = []
    if nn < 0:
        reasons.append(f"n(neither) = {nn} is negative")
    n_ab = na + nb + nn - nt
    if n_ab < 0:
        reasons.append(f"n(A∩B) = {n_ab} < 0: counts exceed the total (inconsistent)")
    if n_ab > min(na, nb):
        reasons.append(
            f"n(A∩B) = {n_ab} exceeds min(n(A), n(B)) = {min(na, nb)}: impossible"
        )
    if na > nt or nb > nt:
        reasons.append(f"a single-set count exceeds the total {nt}")
    return reasons
