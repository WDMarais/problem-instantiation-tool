"""
Trigonometry — ``reduce_sqrt_real`` (2025 Nov P2 5.2, 6 marks).

Printed: a quotient of three reduction factors, two over one, each sin or cos of
(base° ± x) or of −x, at least one base past 360°. Asked:

    simplify  reduce each factor (whole turns off, then the quadrant rule or the
              co-function), and cancel: the quotient is ±sin x or ±cos x      (4)
    real      the x in [0°; 360°] for which the square root of the printed
              quotient is real: the reduced ratio ≥ 0, less the zeros of the
              denominator (where the quotient is undefined)                  (2)

**The method is the model.** Each factor is reduced by
``content.steps.trig_ratios.reduce_quarter`` with S, C standing for sin x, cos x;
the three are collapsed, then the region and the denominator's zeros are read
off the sign of the reduced ratio around the circle.

**The draw.** Each factor's function is sin or cos, its base one of 90°, 180°, …,
720° with + x or − x, or the bare −x (base 0°: never + x, which is no
reduction). At least one base is past 360°, so a whole turn comes off. Drawn
again until the quotient collapses to a single ratio (the denominator's ratio
is one of the numerator's): S·C/C, C·C/C and so on.

Engine-graded: the simplified ratio (1 of 4, symbolic in x) and the set (2 of 2,
``set_solution``). The reductions are hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps.trig_ratios import C, S, X, reduce_quarter
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

BASES = (90, 180, 270, 360, 450, 540, 630, 720)
FACTORS = ("f1", "f2", "f3")  # f1·f2 / f3


class NoSingleRatioError(ValueError):
    """The three reduced factors do not collapse to ± sin x or ± cos x."""


class NoCleanInstanceError(RuntimeError):
    """The draw found no quotient that meets the constraints in the docstring."""


def _collapse(r1, r2, r3):
    q = sympy.cancel(r1 * r2 / r3)
    if q not in (S, -S, C, -C):
        raise NoSingleRatioError(f"{r1}·{r2}/{r3} = {q}")
    return q


def _zeros(ratio) -> sympy.Set:
    """Where ±sin x or ±cos x is 0 in [0°; 360°]."""
    return sympy.FiniteSet(0, 180, 360) if ratio.has(S) else sympy.FiniteSet(90, 270)


def _nonneg(ratio) -> sympy.Set:
    """Where ±sin x or ±cos x is ≥ 0 in [0°; 360°], read off the circle."""
    up = ratio in (S, C)  # + sin or + cos
    if ratio.has(S):  # sin x is 0 at both ends as well
        if up:
            return sympy.Union(sympy.Interval(0, 180), sympy.FiniteSet(360))
        return sympy.Union(sympy.FiniteSet(0), sympy.Interval(180, 360))
    if up:
        return sympy.Union(sympy.Interval(0, 90), sympy.Interval(270, 360))
    return sympy.Interval(90, 270)


OPS = {
    "reduce": lambda fn, base, sign: (reduce_quarter(fn, base, sign, S, C),),
    "collapse": lambda r1, r2, r3: (_collapse(r1, r2, r3),),
    "in_x": lambda ratio: (ratio.subs({S: sympy.sin(X), C: sympy.cos(X)}),),
    "nonneg_region": lambda ratio: (_nonneg(ratio),),
    "zeros": lambda ratio: (_zeros(ratio),),
    "less": lambda region, points: (sympy.Complement(region, points),),
}


def _givens(p: dict) -> dict:
    g = {}
    for f in FACTORS:
        g |= {f"{f}_fn": p[f"{f}_fn"], f"{f}_base": p[f"{f}_base"]}
        g[f"{f}_sign"] = p[f"{f}_sign"]
    return g


def _asks(r) -> tuple[Ask, ...]:
    reduce = tuple(
        Move(
            "reduce",
            {"fn": f"{f}_fn", "base": f"{f}_base", "sign": f"{f}_sign"},
            {f"r_{f}": r[f"r_{f}"]},
        )
        for f in FACTORS
    )
    return (
        Ask(
            "simplify",
            (
                *reduce,
                Move(
                    "collapse",
                    {"r1": "r_f1", "r2": "r_f2", "r3": "r_f3"},
                    {"ratio": r["ratio"]},
                ),
                Move(
                    "in_x",
                    {"ratio": "ratio"},
                    {"answer_simplify": r["answer_simplify"]},
                ),
            ),
            answers=("answer_simplify",),
        ),
        Ask(
            "real",
            (
                Move("nonneg_region", {"ratio": "ratio"}, {"region": r["region"]}),
                Move("zeros", {"ratio": "r_f3"}, {"undefined": r["undefined"]}),
                Move(
                    "less",
                    {"region": "region", "points": "undefined"},
                    {"answer_real": r["answer_real"]},
                ),
            ),
            answers=("answer_real",),
        ),
    )


def model(params: dict) -> ProblemModel:
    """The printed quotient as a problem model: three reductions, the collapse,
    then the set where its root is real."""
    return ProblemModel(
        problem_id="reduce_sqrt_real", givens=_givens(params), asks=_asks(params)
    )


def _factor(rng: random.Random, f: str) -> dict:
    base = rng.choice((0, *BASES))
    sign = -1 if base == 0 else rng.choice((-1, 1))
    return {f"{f}_fn": rng.choice(("sin", "cos")), f"{f}_base": base, f"{f}_sign": sign}


def _gen(rng: random.Random) -> dict:
    for _ in range(1000):
        drawn = {}
        for f in FACTORS:
            drawn |= _factor(rng, f)
        if max(drawn[f"{f}_base"] for f in FACTORS) <= 360:
            continue  # no whole turn to take off
        blank = ProblemModel(
            "reduce_sqrt_real", _givens(drawn), _asks(defaultdict(lambda: None))
        )
        try:
            return {**drawn, **replay(blank, OPS)}
        except NoSingleRatioError:
            continue  # e.g. sin·sin/cos: not one ratio
    raise NoCleanInstanceError("reduce_sqrt_real: no clean instance")


reduce_sqrt_real = Problem(
    id="reduce_sqrt_real",
    type_id="trig_simplify",
    name="Three reduction factors past a whole turn to one ratio, then where its "
    "square root is real",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_simplify",
            "part": "simplify",
        },
        {
            "kind": "set_solution",
            "marks_possible": 2,
            "param_key": "answer_real",
            "part": "real",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="5.2", marks=6),
)
