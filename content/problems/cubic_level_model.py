"""
Calculus — ``cubic_level_model``: a cubic model on an interval, its value at the
start, its turning point inside, and where it changes fastest (NSC P1 calculus
in context).

V(t) = a·t²(t − q) + c on 0 ≤ t ≤ q, printed in that factored form. The parts:

- **start**: V(0) = c;
- **extreme**: expand, V′(t) = 3at² − 2aqt = at(3t − 2q) = 0 gives t = 0, the
  start, or t = 2q/3. For a > 0 that is where V is least, for a < 0 greatest; the
  ends both give c, so the inside point is the answer on the whole interval;
- **fastest**: V′ is a parabola with its turning point at V″(t) = 0, t = q/3. For
  a > 0 V′ is least there, so V is decreasing fastest; for a < 0 increasing
  fastest. The card asks the one that is true, so the answer is the inflection,
  never an endpoint.

q is a multiple of 3, so both times are whole. c keeps V positive on the
interval, with a margin of 10 to 30 percent of the drop or rise: the model is a
volume.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_t = sympy.Symbol("t")

A_CHOICES = (-2, -1, 1, 2)
Q_CHOICES = tuple(range(6, 31, 3))


def v_of(a: int, q: int, c: int) -> sympy.Expr:
    return a * _t**2 * (_t - q) + c


def _gen(rng: random.Random) -> dict:
    a, q = rng.choice(A_CHOICES), rng.choice(Q_CHOICES)
    swing = abs(a) * 4 * q**3 // 27  # |V(2q/3) − c|, whole since 27 | q³
    margin = 10 * round(swing * rng.uniform(0.1, 0.3) / 10 + 1)
    c = swing + margin if a > 0 else margin
    v = sympy.expand(v_of(a, q, c))
    vp = sympy.diff(v, _t)
    return {
        "a": a,
        "q": q,
        "c": c,
        "start": c,
        "derivative": vp,
        "t_extreme": 2 * q // 3,
        "v_extreme": int(v.subs(_t, 2 * q // 3)),
        "extreme_word": "least" if a > 0 else "greatest",
        "second_derivative": sympy.diff(vp, _t),
        "t_fastest": q // 3,
        "fastest_word": "decreasing" if a > 0 else "increasing",
    }


def _step(kind: str, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part}


cubic_level_model = Problem(
    id="cubic_level_model",
    type_id="cubic_level_model",
    name="Cubic model on an interval: the start, the turning point inside, where "
    "it changes fastest",
    artifact_type="practice",
    problem_spec=_gen,
    # Five answer marks; the paper layer adds the hand-marked lines (putting t = 0
    # in, rejecting t = 0 as the start).
    verifier_spec=[
        _step("numeric_equality", "start", "start"),
        _step("symbolic_equality", "derivative", "extreme"),
        _step("numeric_equality", "t_extreme", "extreme"),
        _step("symbolic_equality", "second_derivative", "fastest"),
        _step("numeric_equality", "t_fastest", "fastest"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="9",  # the whole calculus-in-context question
        marks=7,
    ),
)
