"""
Trigonometry — ``double_angle_in_p`` (2024 Nov P2 Q5.2, 4 marks).

Given sin α = p or cos α = p, write an expression in θ in terms of p, where θ is
half of α shifted by a multiple of 45°:

    θ = α/2 + s  (s = ±45°, ±90°, ±135°)   or   θ = s − α/2  (s = 45°, 90°, 135°)

and the expression, over k = 1 to 5, is one of

    sin θ·cos θ        = ½ sin 2θ      (the source's; it wants the ×2/2 step)
    cos²θ − sin²θ      = cos 2θ
    1 − 2sin²θ         = cos 2θ
    2cos²θ − 1         = cos 2θ

2θ is then α turned through 2s, which reduces to ± sin α or ± cos α. Only the
shifts that land on ± the given ratio are drawn: the other ratio is ±√(1 − p²),
with a sign nothing fixes, so those draws are ill-posed and never made.

The 4 marks are engine-graded on the expression in p (symbolic, so any equivalent
form scores).
"""

from __future__ import annotations

import random

import sympy

from content.steps import trig_ratios as tr
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

P = sympy.Symbol("p")
FORMS = ("sin_cos", "diff_sq", "sin_sq", "cos_sq")
# (sign of α/2, shift s)
SHIFTS = tuple((1, s) for s in (-135, -90, -45, 45, 90, 135)) + tuple(
    (-1, s) for s in (45, 90, 135)
)


def _lands_on(fn2: str, sign: int, shift: int, given: str) -> bool:
    reduced = tr.reduce_quarter(fn2, 2 * shift, sign, tr.S, tr.C)
    return reduced.has(tr.S if given == "sin" else tr.C)


def _gen(rng: random.Random) -> dict:
    given = rng.choice(("sin", "cos"))
    form = rng.choice(FORMS)
    k = rng.randint(1, 5)
    c = sympy.Rational(1, 2) if form == "sin_cos" else 1
    amp, fn2 = tr.double_angle_form(form, c, k)
    sign, shift = rng.choice([(g, s) for g, s in SHIFTS if _lands_on(fn2, g, s, given)])
    base = tr.twice(shift)
    reduced = tr.reduce_quarter(fn2, base, sign, tr.S, tr.C)
    return {
        "given": given,
        "form": form,
        "k": k,
        "c": c,
        "sign": sign,
        "shift": shift,
        "amp": amp,
        "fn2": fn2,
        "base": base,
        "reduced": reduced,
        "answer": tr.in_terms_of(amp, reduced, given, P),
    }


double_angle_in_p = Problem(
    id="double_angle_in_p",
    type_id="double_angle_in_p",
    name="A double angle of a shifted half-angle, in terms of p",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 4,
            "param_key": "answer",
            "part": "express",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="5.2", marks=4),
)


OPS = tr.OPS


def model(p: dict) -> ProblemModel:
    """The expression's double angle, 2θ reduced to ± the given ratio, then p."""
    return ProblemModel(
        problem_id=double_angle_in_p.id,
        givens={
            "given": p["given"],
            "form": p["form"],
            "c": p["c"],
            "k": p["k"],
            "sign": p["sign"],
            "shift": p["shift"],
            "S": tr.S,
            "C": tr.C,
            "letter": P,
        },
        asks=(
            Ask(
                "express",
                (
                    Move(
                        "double_angle_form",
                        {"form": "form", "c": "c", "k": "k"},
                        {"amp": p["amp"], "fn2": p["fn2"]},
                    ),
                    Move("twice", {"angle": "shift"}, {"base": p["base"]}),
                    Move(
                        "reduce_quarter",
                        {
                            "fn": "fn2",
                            "base": "base",
                            "sign": "sign",
                            "s": "S",
                            "c": "C",
                        },
                        {"reduced": p["reduced"]},
                    ),
                    Move(
                        "in_terms_of",
                        {
                            "amp": "amp",
                            "reduced": "reduced",
                            "given": "given",
                            "letter": "letter",
                        },
                        {"answer": p["answer"]},
                    ),
                ),
                answers=("answer",),
            ),
        ),
    )
