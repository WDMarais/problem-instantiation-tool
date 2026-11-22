"""
A polynomial over a power of x, split before differentiating —
``derivative_split_quotient`` (2025 November P1 8.2.2, 4 marks).

Printed: y = (a·x^p + b·x^q) / x^m. Asked: dy/dx.

**The method is the split.** Divide each numerator term by x^m, so y is a sum of
powers a·x^(p−m) + b·x^(q−m) (exponent laws; a term below x^m gets a negative
exponent), then the power rule term by term. There is no quotient rule in CAPS:
splitting is the only route, and it is what the marks pay for.

**The draw.** m from 1 to 3; the numerator's exponents p > q from 0 to 5; a from
±1 to ±5 and b from ±1 to ±9. A term whose exponent equals m splits to a constant
and differentiates to 0, and both exponents above m gives a plain polynomial;
both are well-posed and kept at their natural rate (the memo names the constant).
The denominator's coefficient is 1, as in the source, so every split coefficient
stays an integer. The source: y = (2x⁴ + 1)/x², dy/dx = 4x − 2x⁻³.

Engine-graded: dy/dx (2, the two derivative ticks as one answer). Hand-marked: the
two split terms (2), which a symbolic check cannot see, since the split equals y.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")

DENOMINATOR_POWERS = (1, 2, 3)
EXPONENTS = range(0, 6)
LEAD = [a for a in range(-5, 6) if a]
OTHER = [b for b in range(-9, 10) if b]


def power_term(coef: int, exp: int) -> str:
    """c·x^e in LaTeX as a memo writes it: x^{-2} kept as a power, c = ±1 bare."""
    if exp == 0:
        return str(coef)
    lead = {1: "", -1: "-"}.get(coef, str(coef))
    return f"{lead}x" if exp == 1 else f"{lead}x^{{{exp}}}"


def power_sum(terms: list[tuple[int, int]]) -> str:
    """Terms (coef, exp) joined with signs; a zero coefficient left out."""
    out = ""
    for coef, exp in terms:
        if coef == 0:
            continue
        t = power_term(coef, exp)
        if not out:
            out = t
        elif t.startswith("-"):
            out += f" - {t[1:]}"
        else:
            out += f" + {t}"
    return out or "0"


def _gen(rng: random.Random) -> dict:
    m = rng.choice(DENOMINATOR_POWERS)
    q, p = sorted(rng.sample(EXPONENTS, 2))
    a = rng.choice(LEAD)
    b = rng.choice(OTHER)
    split = [(a, p - m), (b, q - m)]
    derived = [(c * e, e - 1) for c, e in split]
    den = "x" if m == 1 else f"x^{{{m}}}"
    y = sum(c * _x**e for c, e in split)
    return {
        "a": a,
        "b": b,
        "p": p,
        "q": q,
        "m": m,
        "function_latex": rf"y = \dfrac{{{power_sum([(a, p), (b, q)])}}}{{{den}}}",
        "split_latex": f"y = {power_sum(split)}",
        "derivative": sympy.diff(y, _x),
        "derivative_latex": power_sum(derived),
        "constant_term": p == m or q == m,
    }


derivative_split_quotient = Problem(
    id="derivative_split_quotient",
    type_id="derivative_split_quotient",
    name="Differentiate a polynomial over a power of x, split first",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "symbolic_equality", "marks_possible": 2, "param_key": "derivative"},
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 November P1",
        question="8.2.2",
        marks=4,  # the two split terms (hand), the two derivative terms (engine)
    ),
)
