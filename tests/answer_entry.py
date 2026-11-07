"""
What a student would type for an answer, for tests that hand the grader one.

Submit a *string*, as typed. A Python float is not what anyone types, and sympy
compares it to a fraction at the float's own 53 bits, so the float nearest 1/3
passes even an exact-form grader (pinned in test_verifier_decimal_tolerance).
Whether a typed decimal earns the mark is the grader's call, per spec: this module
only produces the input, and never restates a tolerance.
"""

from __future__ import annotations

from problem_instantiation_tool.verifier import _exact_rational


def calc_decimal(value, dp: int = 2) -> str:
    """The value as a calculator shows it, rounded to dp decimals: "0.33" for 1/3."""
    return f"{float(value):.{dp}f}"


def exact_at(value, dp: int = 2) -> bool:
    """Whether the dp-decimal is the value itself (−1/4 → "-0.25"), read the way
    the grader reads a typed decimal: through its printed digits."""
    return _exact_rational(calc_decimal(value, dp)) == value
