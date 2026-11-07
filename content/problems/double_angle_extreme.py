"""
Trigonometry — ``double_angle_extreme`` (2024 Nov P2 Q6.3, 4 marks).

g(x) is printed in a double-angle form in disguise:

    (c − 2c·sin²x)/k  = (c/k)·cos 2x
    (2c·cos²x − c)/k  = (c/k)·cos 2x
    (2c·sin x·cos x)/k = (c/k)·sin 2x

    1  the maximum (or minimum) value of g      ±|c/k|
    2  the smallest x in the interval where g takes it

c is ±1 to ±6 and k is 2 to 5, so the value is usually a fraction (the source's
4/3) and sometimes whole. The interval is (0°; 360°] (the source's, which leaves out
x = 0°) or [0°; 360°).

All 4 headline marks are engine-graded: the value on its exact form (a rounded
decimal earns nothing), the angle in degrees. Every draw is well-posed, so there is
no F1 scope predicate.
"""

from __future__ import annotations

import random

from content.steps import trig_ratios as tr
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

FORMS = ("sin_sq", "cos_sq", "sin_cos")
# (lo, lo_open, hi, hi_open)
INTERVALS = ((0, True, 360, False), (0, False, 360, True))


def _gen(rng: random.Random) -> dict:
    form = rng.choice(FORMS)
    c = rng.choice((1, -1)) * rng.randint(1, 6)
    k = rng.randint(2, 5)
    which = rng.choice(("max", "min"))
    lo, lo_open, hi, hi_open = rng.choice(INTERVALS)
    amp, fn2 = tr.double_angle_form(form, c, k)
    return {
        "form": form,
        "c": c,
        "k": k,
        "which": which,
        "lo": lo,
        "lo_open": lo_open,
        "hi": hi,
        "hi_open": hi_open,
        "amp": amp,
        "fn2": fn2,
        "answer_value": tr.extreme_value(amp, which),  # 1
        "answer_x": tr.extreme_x(fn2, amp, which, lo, lo_open),  # 2
    }


double_angle_extreme = Problem(
    id="double_angle_extreme",
    type_id="double_angle_extreme",
    name="A double angle in disguise — its maximum or minimum, and where",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 3,
            "param_key": "answer_value",
            "part": "value",
            "require_exact_form": True,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_x",
            "part": "x",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="6.3", marks=4),
)


OPS = tr.OPS


def model(p: dict) -> ProblemModel:
    """g in a disguised double-angle form: its max or min, and the smallest x in
    the interval where g takes it."""
    return ProblemModel(
        problem_id=double_angle_extreme.id,
        givens={
            "form": p["form"],
            "c": p["c"],
            "k": p["k"],
            "which": p["which"],
            "lo": p["lo"],
            "lo_open": p["lo_open"],
        },
        asks=(
            Ask(
                "value",
                (
                    Move(
                        "double_angle_form",
                        {"form": "form", "c": "c", "k": "k"},
                        {"amp": p["amp"], "fn2": p["fn2"]},
                    ),
                    Move(
                        "extreme_value",
                        {"amp": "amp", "which": "which"},
                        {"answer_value": p["answer_value"]},
                    ),
                ),
                answers=("answer_value",),
            ),
            Ask(
                "x",
                (
                    Move(
                        "extreme_x",
                        {
                            "fn2": "fn2",
                            "amp": "amp",
                            "which": "which",
                            "lo": "lo",
                            "lo_open": "lo_open",
                        },
                        {"answer_x": p["answer_x"]},
                    ),
                ),
                answers=("answer_x",),
            ),
        ),
    )
