"""In-scope predicates (F1) for the problems in
``content.problems.interest_simple_compound``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.interest_simple_compound import interest_simple_compound
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(interest_simple_compound)
def interest_simple_compound_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an amount in two equal halves, one at s% simple and one at c%
    compound interest for n years, a target for the compound half, and a separate
    principal that grows to a printed whole-dollar value in N years. The tutee
    finds both values, the percentage increase, the years to pass the target and
    the rate. In scope when each half is a whole number of hundreds of dollars
    $1000 to $5000; s and c are 1% to 6% in half percents; n is 2 to 15; the
    target is a whole number of hundreds above the half and at most double it;
    the separate principal is $1000 to $10 000 in hundreds, N is 5 to 20, and the
    printed value is whole dollars implying a rate of 1% to 8% (with a cent's
    room either side) — checked in fractions, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    ints = ("half", "n", "target", "b_principal", "b_years", "b_amount")
    bad = [k for k in ints if not isinstance(p[k], int) or isinstance(p[k], bool)]
    if bad:
        return [f"{', '.join(bad)} not whole numbers"]
    half, target = p["half"], p["target"]
    if half % 100 or not 1000 <= half <= 5000:
        reasons.append(f"half ${half} not hundreds from $1000 to $5000")
    for key in ("s", "c"):
        rate = Fraction(str(p[key]))
        if (2 * rate).denominator != 1 or not 1 <= rate <= 6:
            reasons.append(f"{key} = {rate}% not 1% to 6% in half percents")
    if not 2 <= p["n"] <= 15:
        reasons.append(f"n = {p['n']} years outside 2 to 15")
    if target % 100 or not half < target <= 2 * half:
        reasons.append(f"target ${target} not hundreds above ${half} up to double")
    bp, by, ba = p["b_principal"], p["b_years"], p["b_amount"]
    if bp % 100 or not 1000 <= bp <= 10000:
        reasons.append(f"principal ${bp} not hundreds from $1000 to $10 000")
    if not 5 <= by <= 20:
        reasons.append(f"N = {by} years outside 5 to 20")
    growth = (ba / bp) ** (1 / by) - 1
    if not 0.0099 <= growth <= 0.0801:
        reasons.append(f"${bp} to ${ba} in {by} years is {100 * growth:.3f}% a year")
    return reasons
