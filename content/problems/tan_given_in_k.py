"""
Trigonometry — ``tan_given_in_k`` (2025 Nov P2 5.1, 11 marks).

Given tan θ = k for an acute θ, write three ratios in terms of k:

    cofunction  sin(90° − θ) or cos(90° − θ): from the triangle with sides k and
                1, hypotenuse √(k² + 1), it is cos θ = 1/√(k² + 1) or
                sin θ = k/√(k² + 1)                                      (2)
    quotient    2 sin a cos a over a disguised ±2 cos 2a, a = θ/2: the source's
                −2 + 4 sin² a, or 2 − 4 sin² a, 4 cos² a − 2, 2 − 4 cos² a.
                It is sin θ/(±2 cos θ) = ±k/2                            (5)
    compound    sin |2θ − 90°|: the difference of θ and 90° − θ, expanded:
                sin²θ − cos²θ = (k² − 1)/(k² + 1) when θ > 45°, the
                negative of that below                                   (4)

**The draw.** θ is an even number of degrees from 2° to 88° (so a = θ/2 is
whole), not 30° or 60° (k would be a known surd, not an unknown). The co-function
and the denominator's disguise are drawn independently.

Engine-graded: the co-function and the quotient (1 mark each, symbolic in k). The
compound part is hand-marked: other routes to the same angle (sin 10° as
sin(60° − 50°)) give answers that agree only at k = tan θ, which symbolic
equality in k cannot see.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

K = sympy.Symbol("k")
# the quotient's denominator: its LaTeX in a (the half angle) and its value as a
# multiple of cos θ
DENOMINATORS = (
    (r"-2 + 4\sin^2 {a}", -2),
    (r"2 - 4\sin^2 {a}", 2),
    (r"4\cos^2 {a} - 2", 2),
    (r"2 - 4\cos^2 {a}", -2),
)
THETAS = tuple(t for t in range(2, 90, 2) if t not in (30, 60))


def _hyp(k):
    return sympy.sqrt(k**2 + 1)


OPS = {
    # the triangle for tan θ = k: opposite k, adjacent 1
    "hypotenuse": lambda k: (_hyp(k),),
    # sin θ and cos θ from that triangle
    "sides": lambda k, hyp: (k / hyp, 1 / hyp),
    # fn(90° − θ) is the co-ratio of θ
    "cofunction": lambda fn, sin, cos: (cos if fn == "sin" else sin,),
    # 2 sin a cos a = sin θ over (multiple)·cos θ
    "double_quotient": lambda sin, cos, multiple: (
        sympy.simplify(sin / (multiple * cos)),
    ),
    # sin |2θ − 90°| = ± (sin²θ − cos²θ), + when θ > 45°
    "compound_difference": lambda theta, sin, cos: (
        sympy.cancel((1 if theta > 45 else -1) * (sin**2 - cos**2)),
    ),
}


def _gen(rng: random.Random) -> dict:
    theta = rng.choice(THETAS)
    fn = rng.choice(("sin", "cos"))
    form = rng.randrange(len(DENOMINATORS))
    p = {
        "theta": theta,
        "k": K,
        "cof_fn": fn,
        "cof_angle": 90 - theta,
        "half": theta // 2,
        "den_form": form,
        "multiple": DENOMINATORS[form][1],
        "comp_angle": abs(2 * theta - 90),
    }
    blank = model(
        {
            **p,
            "hyp": None,
            "sin": None,
            "cos": None,
            "ans_cof": None,
            "ans_quot": None,
            "ans_comp": None,
        }
    )
    return {**p, **replay(blank, OPS)}


def model(p: dict) -> ProblemModel:
    """tan θ = k as a triangle, then each ratio from its sides."""
    return ProblemModel(
        problem_id="tan_given_in_k",
        givens={
            "k": p["k"],
            "theta": p["theta"],
            "cof_fn": p["cof_fn"],
            "multiple": p["multiple"],
        },
        asks=(
            Ask(
                "cofunction",
                (
                    Move("hypotenuse", {"k": "k"}, {"hyp": p["hyp"]}),
                    Move(
                        "sides",
                        {"k": "k", "hyp": "hyp"},
                        {"sin": p["sin"], "cos": p["cos"]},
                    ),
                    Move(
                        "cofunction",
                        {"fn": "cof_fn", "sin": "sin", "cos": "cos"},
                        {"ans_cof": p["ans_cof"]},
                    ),
                ),
                answers=("ans_cof",),
            ),
            Ask(
                "quotient",
                (
                    Move(
                        "double_quotient",
                        {"sin": "sin", "cos": "cos", "multiple": "multiple"},
                        {"ans_quot": p["ans_quot"]},
                    ),
                ),
                answers=("ans_quot",),
            ),
            Ask(
                "compound",
                (
                    Move(
                        "compound_difference",
                        {"theta": "theta", "sin": "sin", "cos": "cos"},
                        {"ans_comp": p["ans_comp"]},
                    ),
                ),
                answers=(),
            ),
        ),
    )


tan_given_in_k = Problem(
    id="tan_given_in_k",
    type_id="trig_given_ratio",
    name="Given tan θ = k: a co-function, a double-angle quotient and a compound "
    "angle in terms of k",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "ans_cof",
            "part": "cofunction",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "ans_quot",
            "part": "quotient",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="5.1", marks=11),
)
