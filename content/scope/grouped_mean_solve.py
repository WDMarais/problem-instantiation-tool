"""In-scope predicates (F1) for the problems in
``content.problems.grouped_mean_solve``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.grouped_mean_solve import grouped_mean_solve
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# ── statistics solve-mode family (ladder 6) ─────────────────────────────────────
#
# Of the four stats archetypes only ``grouped_mean_solve`` is solve-for-unknown: the
# tutee recovers a single missing frequency k from the presented table and the stated
# estimated mean. The other three (mean/σ, one-var five-number, grouped read-offs) are
# forward read-offs — the dataset IS the draw, answers are whatever it produces, and any
# degeneracy is guarded in the generator — so they carry no F1 surface and no predicate.
#
# The load-bearing property here is that k is a *count*: the linear equation
# x̄ = (Σ_known f·m + k·m_j)/(Σ_known f + k) must yield a positive whole-number k. We
# recover k from the presented midpoints/frequencies/mean — NOT the generator's stored
# ``unknown_frequency`` — so a construction regression that leaks a fractional or
# out-of-band k (or an unknown class whose midpoint equals the mean, dividing by zero)
# is caught here.
_GROUPED_MEAN_K_RANGE = (1, 40)  # grouped_mean_solve draws k as a whole frequency 1..40


@in_scope_of(grouped_mean_solve)
def grouped_mean_solve_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a grouped table (midpoints + frequencies, one class blank) and the
    stated estimated mean x̄. The tutee solves the single linear equation in the unknown
    frequency k. Re-derive k = (x̄·Σ_known f − Σ_known f·m)/(m_j − x̄) from the shown
    table and demand it is a positive whole number in band."""
    p = instance.params
    mids = p["midpoints"]
    freqs = p["frequencies"]  # None marks the unknown class
    j = p["unknown_index"]
    xbar = p["mean_given"]
    reasons: list[str] = []

    m_j = mids[j]
    if m_j == xbar:
        reasons.append(
            f"unknown-class midpoint {m_j} equals the mean {xbar}: divides by zero"
        )
        return reasons

    sum_known_f = sum(f for i, f in enumerate(freqs) if i != j)
    sum_known_fm = sum(f * mids[i] for i, f in enumerate(freqs) if i != j)
    num = xbar * sum_known_f - sum_known_fm
    den = m_j - xbar
    if num % den != 0:
        reasons.append(
            f"solved frequency ({num})/({den}) is not an integer: k must be a count"
        )
        return reasons

    k = num // den
    k_lo, k_hi = _GROUPED_MEAN_K_RANGE
    if not (k_lo <= k <= k_hi):
        reasons.append(f"solved frequency k={k} outside band [{k_lo}, {k_hi}]")
    if "unknown_frequency" in p and k != p["unknown_frequency"]:
        reasons.append(
            f"stored k={p['unknown_frequency']} disagrees with recovered k={k}"
        )
    return reasons
