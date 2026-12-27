"""
Trigonometry — ``terminal_arm_compound`` (2024 Nov P2 Q5.1, 8 marks).

A point P(x; y) is drawn on the terminal arm of A, with x and y the legs of a
Pythagorean triple, so r is whole. Without a calculator:

    1  sin A or cos A               r = √(x² + y²), then y/r or x/r
    2  cos 2A or sin 2A             a double-angle form, from P's ratios
    3  sin(A ± B) or cos(A ± B)     B's other ratio from sin B or cos B and an
                                    interval (its sign picks the quadrant), then
                                    the compound-angle expansion

P is in any quadrant. B's ratio is ±m/n from a triple too, so every answer is a
fraction, as in the source. B's interval is drawn from intervals of two or three
quadrants where the given sign holds in exactly one (the source's 90° < B < 360°
for a positive sine).

All 8 headline marks are engine-graded on the exact value (``require_exact_form``,
as a no-calculator question). The model follows a slip in 1 through into 2 and 3.
Every draw is well-posed, so there is no F1 scope predicate.
"""

from __future__ import annotations

import random

import sympy

from content.steps import trig_ratios as tr
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

TRIPLES = ((3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25))
# intervals of two or three quadrants, (lo°; hi°)
INTERVALS = ((0, 180), (90, 270), (180, 360), (-90, 90), (90, 360), (0, 270))
_QUAD_SIGNS = {1: (1, 1), 2: (-1, 1), 3: (-1, -1), 4: (1, -1)}


def _leg_pair(rng: random.Random) -> tuple[int, int, int]:
    a, b, r = rng.choice(TRIPLES)
    return (a, b, r) if rng.random() < 0.5 else (b, a, r)


def _b_interval(rng: random.Random, fn: str, value) -> tuple[int, int]:
    fits = []
    for lo, hi in INTERVALS:
        try:
            tr.quadrant(fn, value, lo, hi)
        except tr.QuadrantNotFixedError:
            continue
        fits.append((lo, hi))
    return rng.choice(fits)


def params_of(x, y, fn1, dbl, fn_b, value_b, lo, hi, comp_fn, op) -> dict:
    """P(x; y) on A's terminal arm, fn_b B = value_b on (lo°; hi°), and the three
    answers."""
    r = tr.radius(x, y)
    fn1_other = "sin" if fn1 == "cos" else "cos"
    ratio = tr.point_ratio(fn1, x, y, r)
    other_a = tr.point_ratio(fn1_other, x, y, r)
    sa, ca = (ratio, other_a) if fn1 == "sin" else (other_a, ratio)
    answer_double = tr.cos_double(sa, ca) if dbl == "cos" else tr.sin_double(sa, ca)
    quad_b = tr.quadrant(fn_b, value_b, lo, hi)
    other_b = tr.other_ratio(fn_b, value_b, quad_b)
    sb, cb = (value_b, other_b) if fn_b == "sin" else (other_b, value_b)
    return {
        "x": x,
        "y": y,
        "r": r,
        "fn1": fn1,
        "other_a": other_a,
        "dbl": dbl,
        "fn_b": fn_b,
        "value_b": value_b,
        "lo": lo,
        "hi": hi,
        "quad_b": quad_b,
        "other_b": other_b,
        "comp_fn": comp_fn,
        "op": op,
        "answer_ratio": ratio,  # 1
        "answer_double": answer_double,  # 2
        "answer_compound": tr.compound(comp_fn, op, sa, ca, sb, cb),  # 3
    }


_B = ("sin", sympy.Rational(15, 17), -90, 90)  # sin B = 15/17, −90° < B < 90°
# one draw per run of moves the model can have (content.model_catalogue.Family)
SCENARIOS = {
    "cos of the double angle": params_of(12, 5, "sin", "cos", *_B, "sin", -1),
    "sin of the double angle": params_of(-3, -4, "cos", "sin", *_B, "cos", 1),
}


def _gen(rng: random.Random) -> dict:
    a, b, _ = _leg_pair(rng)
    sx, sy = _QUAD_SIGNS[rng.randint(1, 4)]
    fn1 = rng.choice(("cos", "sin"))
    dbl = rng.choice(("cos", "sin"))
    m, _, n = _leg_pair(rng)
    fn_b = rng.choice(("sin", "cos"))
    value_b = rng.choice((1, -1)) * sympy.Rational(m, n)
    lo, hi = _b_interval(rng, fn_b, value_b)
    comp_fn = rng.choice(("sin", "cos"))
    op = rng.choice((1, -1))
    return params_of(sx * a, sy * b, fn1, dbl, fn_b, value_b, lo, hi, comp_fn, op)


def _step(marks: int, key: str, part: str) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        "require_exact_form": True,
    }


terminal_arm_compound = Problem(
    id="terminal_arm_compound",
    type_id="terminal_arm_compound",
    name="A point on the terminal arm — a ratio, a double angle, a compound angle",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step(2, "answer_ratio", "ratio"),
        _step(2, "answer_double", "double"),
        _step(4, "answer_compound", "compound"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="5.1", marks=8),
)


OPS = tr.OPS


def model(p: dict) -> ProblemModel:
    """P(x; y) on A's terminal arm and sin B or cos B on an interval: a ratio of
    A, a double angle of A, and a compound angle of A and B."""
    fn1_other = "sin" if p["fn1"] == "cos" else "cos"
    sa, ca = (
        ("answer_ratio", "other_a")
        if p["fn1"] == "sin"
        else ("other_a", "answer_ratio")
    )
    sb, cb = ("value_b", "other_b") if p["fn_b"] == "sin" else ("other_b", "value_b")
    dbl_op = "cos_double" if p["dbl"] == "cos" else "sin_double"
    return ProblemModel(
        problem_id=terminal_arm_compound.id,
        givens={
            "x": p["x"],
            "y": p["y"],
            "fn1": p["fn1"],
            "fn1_other": fn1_other,
            "fn_b": p["fn_b"],
            "value_b": p["value_b"],
            "lo": p["lo"],
            "hi": p["hi"],
            "comp_fn": p["comp_fn"],
            "op": p["op"],
        },
        asks=(
            Ask(
                "ratio",
                (
                    Move("radius", {"x": "x", "y": "y"}, {"r": p["r"]}),
                    Move(
                        "point_ratio",
                        {"fn": "fn1", "x": "x", "y": "y", "r": "r"},
                        {"answer_ratio": p["answer_ratio"]},
                    ),
                ),
                answers=("answer_ratio",),
            ),
            Ask(
                "double",
                (
                    Move(
                        "point_ratio",
                        {"fn": "fn1_other", "x": "x", "y": "y", "r": "r"},
                        {"other_a": p["other_a"]},
                    ),
                    Move(
                        dbl_op,
                        {"s": sa, "c": ca},
                        {"answer_double": p["answer_double"]},
                    ),
                ),
                answers=("answer_double",),
            ),
            Ask(
                "compound",
                (
                    Move(
                        "quadrant",
                        {"fn": "fn_b", "value": "value_b", "lo": "lo", "hi": "hi"},
                        {"quad_b": p["quad_b"]},
                    ),
                    Move(
                        "other_ratio",
                        {"fn": "fn_b", "value": "value_b", "quad": "quad_b"},
                        {"other_b": p["other_b"]},
                    ),
                    Move(
                        "compound",
                        {
                            "fn": "comp_fn",
                            "op": "op",
                            "sa": sa,
                            "ca": ca,
                            "sb": sb,
                            "cb": cb,
                        },
                        {"answer_compound": p["answer_compound"]},
                    ),
                ),
                answers=("answer_compound",),
            ),
        ),
    )
