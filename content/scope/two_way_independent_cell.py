"""In-scope predicates (F1) for the problems in
``content.problems.two_way_independent_cell``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.two_way_independent_cell import two_way_independent_cell
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(two_way_independent_cell)
def two_way_independent_cell_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a 2×2 survey table with totals; the second group's counts m₁,
    m₂ and the grand total N printed, the rest letters; group 2 and choice 1
    said to be independent. Worked here from the printed numbers: f = m₁ + m₂,
    e from m₁N = fe (exact), then every cell by subtraction. In scope when e is a
    whole number, every cell of the completed table is at least 1 (else a group
    or a choice is empty and independence says nothing), and the stored totals,
    b and the probabilities are the ones found here."""
    p = instance.params
    n, m1, m2 = p["total"], p["m1"], p["m2"]
    f = m1 + m2
    if not 0 < f < n:
        return [f"group 2's total {f} leaves no room in N = {n}"]
    e = Fraction(m1 * n, f)
    if e.denominator != 1:
        return [f"e = {e} is not a whole number"]
    e = int(e)
    d, c = n - e, n - f
    a, b = e - m1, d - m2
    out = []
    if min(a, b, m1, m2) < 1:
        out.append(f"a cell under 1: a = {a}, b = {b}, m₁ = {m1}, m₂ = {m2}")
    want = {
        "row2": f,
        "col1": e,
        "a": a,
        "b": b,
        "c": c,
        "d": d,
        "p_joint": Fraction(m1, n),
        "p_row": Fraction(f, n),
        "p_answer": Fraction(b, n),
    }
    for key, value in want.items():
        if Fraction(str(p[key])) != value:
            out.append(f"stored {key} {p[key]}, expected {value}")
    return out
