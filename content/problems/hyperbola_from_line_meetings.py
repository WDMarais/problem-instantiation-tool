"""
Functions & Graphs — ``hyperbola_from_line_meetings`` (2025 November P1 Q6, 8 marks).

A hyperbola f(x) = a/(x + p) + q and a line g(x) = x + c are drawn, no numbers on
the figure; g crosses the x-axis where f's vertical asymptote does. Asked, in the
source's order:

    x_int     g's x-intercept in terms of p: (−p; 0)                          (1)
    equation  f's equation, from where g meets f's horizontal asymptote
              (x = h), meets f (x = x_f) and the y-axis                      (5)
    shift     the translation that takes g onto the axis of symmetry of f
              that cuts f                                                     (2)

**The method.** g's x-intercept is (−c; 0) and lies on x = −p, so p = c. g meets
y = q at x = h, so q = h + c. f and g meet on the y-axis: c = a/c + h + c, so
a = −hc. They meet at x_f too: x_f + c = −hc/(x_f + c) + h + c, which is linear
in c once multiplied out: x_f·c = −(x_f − h)·x_f, c = h − x_f. Then a and q.

The axes of symmetry of f are y = ±(x + p) + q; the one with gradient 1 is
y = x + c + q, so g moves q vertically (or −q horizontally). It cuts f only when
a > 0.

**The draw (backward, from the two printed x-values).** x_f from ±2 to ±8 and h
strictly between 0 and x_f, which is a > 0 (a = h(x_f − h)): with a < 0 the
gradient-1 axis misses f and 6.3 has no answer. q = 2h − x_f = 0 is rejected: g
is then already that axis. Nothing else; c = h − x_f is never 0. The source: h = 1,
x_f = 3, so c = −2, a = 2, q = −1: f(x) = 2/(x − 2) − 1.

Engine-graded: −p (1), a and q (2). Hand-marked: q = h + c, f in terms of c, the
x_f substitution (3), and the translation (2).
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

P = sympy.Symbol("p")


def _gen(rng: random.Random) -> dict:
    while True:
        sign = rng.choice((1, -1))
        x_f = sign * rng.randint(2, 8)
        h = sign * rng.randint(1, abs(x_f) - 1)
        q = 2 * h - x_f
        if q == 0:
            continue  # g is already the axis of symmetry
        break
    c = h - x_f
    a = h * (x_f - h)
    return {
        "h": h,
        "x_f": x_f,
        "c": c,
        "a": a,
        "p": c,
        "q": q,
        "x_int": -P,
    }


hyperbola_from_line_meetings = Problem(
    id="hyperbola_from_line_meetings",
    type_id="hyperbola_and_line",
    name="A hyperbola found from where a line through its asymptote's foot meets it",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "x_int",
            "pad": "expression",
            "asks": "the $x$-coordinate",
            "letters": "p",
            "part": "x_int",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "a",
            "pad": "number",
            "asks": "$a$",
            "part": "equation",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "q",
            "pad": "number",
            "asks": "$q$",
            "part": "equation",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="6", marks=8),
)
