"""
A linear function differentiated from first principles —
``derivative_first_principles_linear`` (2025 November P1 8.1, 4 marks).

Printed: f(x) = bx + c. Asked: f′(x) from first principles.

**The method is the definition.** Write f(x + h) = b(x + h) + c, substitute it and
f(x) into [f(x + h) − f(x)]/h, simplify the numerator to bh (the c cancels and so
does bx), divide by h, then let h → 0. The limit of a constant is the constant, so
f′(x) = b: a straight line's gradient, found the long way.

A sibling of ``derivative_first_principles`` (the quadratic, 5 marks) rather than
a mode of it, so the served papers' draws stay as they are.

**The draw.** b from ±1 to ±9 (b = 0 is a constant function, a different and
degenerate ask); c from −9 to 9, 0 at its natural rate (then f(x + h) − f(x) is
bh with nothing to cancel but bx). The source: f(x) = −2x + 3, f′(x) = −2.

Engine-graded: the simplified numerator f(x + h) − f(x) = bh (the simplification
tick) and f′(x) = b (the answer tick). Hand-marked: f(x + h) written out and the
substitution into the definition, the memo's first two ticks. Grading the
quotient instead of the numerator would be hollow here: for a line it equals the
derivative.
"""

from __future__ import annotations

import random

import sympy

from content.problems.derivative_split_quotient import power_sum
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x, _h = sympy.symbols("x h")

SLOPES = [b for b in range(-9, 10) if b]
INTERCEPTS = list(range(-9, 10))


def _gen(rng: random.Random) -> dict:
    b = rng.choice(SLOPES)
    c = rng.choice(INTERCEPTS)
    f = b * _x + c
    difference = sympy.expand(f.subs(_x, _x + _h) - f)
    return {
        "b": b,
        "c": c,
        "function_latex": f"f(x) = {power_sum([(b, 1), (c, 0)])}",
        "difference": difference,  # b·h
        "derivative": sympy.Integer(b),
    }


derivative_first_principles_linear = Problem(
    id="derivative_first_principles_linear",
    type_id="derivative_first_principles",
    name="Differentiate a linear function from first principles",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "symbolic_equality", "marks_possible": 1, "param_key": "difference"},
        {"kind": "symbolic_equality", "marks_possible": 1, "param_key": "derivative"},
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 November P1",
        question="8.1",
        marks=4,  # f(x+h), substitution (hand); simplification, answer (engine)
    ),
)
