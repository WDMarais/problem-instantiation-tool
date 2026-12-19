"""In-scope predicates (F1) for the problems in
``content.problems.telescoping_product``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

import sympy

from content.problems.telescoping_product import telescoping_product
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(telescoping_product)
def telescoping_product_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (1 + d/s)(1 + d/(s + d))···(1 + d/N), N ≥ s, in a drawn letter.
    The tutee telescopes it to (N + d)/s and names every N that makes it whole. In
    scope when s ≥ 2 and d ≥ 1 are integers, the stored product agrees with the
    factors multiplied out with Fractions, and the listed members (and the
    first/period form) are exactly the first N on the list that give an integer —
    checked independently of the generator."""
    p = instance.params
    s, d = p["start"], p["step"]
    if not (isinstance(s, int) and s >= 2 and isinstance(d, int) and d >= 1):
        return [f"s = {s!r}, d = {d!r}: want integers, s ≥ 2 and d ≥ 1"]
    out = []
    big = sympy.Symbol(p["letter"])
    if p["product"].free_symbols != {big}:
        out.append(f"product {p['product']} is not in the letter {p['letter']}")
        return out
    prod, whole = Fraction(1), []
    for last in range(s, 400, d):
        prod *= 1 + Fraction(d, last)
        if sympy.Rational(p["product"].subs(big, last)) != prod:
            out.append(f"stored product is not the factors' product at {last}")
            break
        if prod.denominator == 1:
            whole.append(last)
    k = len(p["members"])
    if whole[:k] != list(p["members"]):
        out.append(f"members {p['members']}, but it is whole at {whole[:k]}")
    form = [p["first"] + i * p["period"] for i in range(len(whole))]
    if whole != form:
        out.append(f"{p['first']} + {p['period']}j is not the whole list")
    if p["every"] != (whole == list(range(s, 400, d))):
        out.append(f"every = {p['every']} disagrees with the list")
    return out
