"""
Analytical geometry — ``right_triangle_circumcentre`` (2023 Nov P2 3, 20 marks).

A triangle LSN is printed by its three vertices, with the right angle at L. θ is the
inclination of SN. Asked, in the source's order:

    side         the length SL, in surd form                                   (2)
    gradient     the gradient of SN                                            (2)
    inclination  θ, from tan θ = m_SN                                          (2)
    angle_n      LN̂S, from the inclinations of LN and SN                       (3)
    parallel     the line through L parallel to SN                             (3)
    area         ½ · SL · LN, the legs being perpendicular                     (3)
    centre       P, equidistant from L, S and N: the midpoint of SN, since the
                 right angle makes SN a diameter of the circle through them     (3)
    angle_p      LP̂S, the angle at the centre on arc LS: twice LN̂S             (2)

**The method is the model.** The generator draws L, S and N and replays
``model()``'s moves through ``content.steps.lines`` for every answer.

**The draw.** The legs run along a direction (a; b) and its quarter turn: S =
L + s·(a; b) and N = L + n·(∓b; ±a), with a and b whole and from 1 to 3 in size,
coprime (so s and n are the legs' true multiples), and s, n from 1 to 4. The right
angle at L is then exact, and SL = s√(a² + b²) is a surd (a² + b² is 2, 5, 10 or
13, never a square). Neither leg is vertical or horizontal, since a and b are not 0.
Rejected: SN vertical (no gradient, no θ) or horizontal (θ = 0, no angle with the
x-axis to mark), and any vertex more than 9 from the origin, which the diagram
draws with its axes. P is a half-integer point when s·a and n·b differ in parity;
LP lies along the x-axis's direction (the source's P(1; 1) beside L(−4; 1)) only
now and then, so the memo takes LP̂S as twice LN̂S, which always holds.

Engine-graded: SL, m_SN, θ, m_LN and LN̂S, the parallel line, LN and the area,
P's two coordinates, and LP̂S (11 of 20). The rest of the working is hand-marked.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

from content.steps import lines
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = lines.OPS
_REACH = 9  # the largest |coordinate| of a vertex the diagram holds
_DIRECTIONS = tuple(
    (a, b)
    for a in range(-3, 4)
    for b in range(-3, 4)
    if a and b and math.gcd(abs(a), abs(b)) == 1
)


class NoCleanInstanceError(RuntimeError):
    """The draw found no triangle that meets the constraints in the docstring."""


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` while the
    generator replays them)."""
    return (
        Ask(
            "side",
            (Move("length", {"p": "S", "q": "L"}, {"SL": r["SL"]}),),
            answers=("SL",),
        ),
        Ask(
            "gradient",
            (Move("gradient", {"p": "S", "q": "N"}, {"m_SN": r["m_SN"]}),),
            answers=("m_SN",),
        ),
        Ask(
            "inclination",
            (Move("inclination", {"m": "m_SN"}, {"theta": r["theta"]}),),
            answers=("theta",),
        ),
        Ask(
            "angle_n",
            (
                Move("gradient", {"p": "L", "q": "N"}, {"m_LN": r["m_LN"]}),
                Move("inclination", {"m": "m_LN"}, {"incl_LN": r["incl_LN"]}),
                Move(
                    "angle_between_inclinations",
                    {"theta1": "incl_LN", "theta2": "theta"},
                    {"angle_N": r["angle_N"]},
                ),
            ),
            answers=("m_LN", "angle_N"),
        ),
        Ask(
            "parallel",
            (
                Move("intercept", {"m": "m_SN", "point": "L"}, {"c_par": r["c_par"]}),
                Move("line", {"m": "m_SN", "c": "c_par"}, {"par_line": r["par_line"]}),
            ),
            answers=("par_line",),
        ),
        Ask(
            "area",
            (
                Move("length", {"p": "L", "q": "N"}, {"LN": r["LN"]}),
                Move(
                    "right_triangle_area",
                    {"leg1": "SL", "leg2": "LN"},
                    {"area": r["area"]},
                ),
            ),
            answers=("LN", "area"),
        ),
        Ask(
            "centre",
            (
                Move(
                    "midpoint_coords",
                    {"p": "S", "q": "N"},
                    {"P_x": r["P_x"], "P_y": r["P_y"]},
                ),
            ),
            answers=("P_x", "P_y"),
        ),
        Ask(
            "angle_p",
            (
                Move(
                    "angle_at_centre",
                    {"inscribed": "angle_N"},
                    {"angle_P": r["angle_P"]},
                ),
            ),
            answers=("angle_P",),
        ),
    )


def _givens(p: dict) -> dict:
    return {"L": p["L"], "S": p["S"], "N": p["N"]}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: the three printed vertices, one ask
    per part in the paper's order. The env is shared, so 3.4 reads 3.3's θ, the
    area 3.1's SL and LP̂S 3.4's LN̂S."""
    return ProblemModel(
        problem_id="right_triangle_circumcentre",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    for _ in range(1000):
        a, b = rng.choice(_DIRECTIONS)
        s, n = rng.randint(1, 4), rng.randint(1, 4)
        turn = rng.choice((1, -1))
        lx, ly = rng.randint(-_REACH, _REACH), rng.randint(-_REACH, _REACH)
        L = (lx, ly)
        S = (lx + s * a, ly + s * b)
        N = (lx - turn * n * b, ly + turn * n * a)
        if S[0] == N[0] or S[1] == N[1]:
            continue  # SN vertical or horizontal
        if any(abs(c) > _REACH for c in (*S, *N)):
            continue
        drawn = {"L": L, "S": S, "N": N}
        blank = ProblemModel(
            "right_triangle_circumcentre",
            _givens(drawn),
            _asks(defaultdict(lambda: None)),  # results come from the replay
        )
        return {**drawn, **replay(blank, OPS)}
    raise NoCleanInstanceError("right_triangle_circumcentre: no clean instance")


def _step(key: str, part: str, kind: str = "symbolic_equality", **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **extra}


def _angle(key: str, part: str) -> dict:
    return _step(key, part, "numeric_equality", tolerance=0.05)


right_triangle_circumcentre = Problem(
    id="right_triangle_circumcentre",
    type_id="analytic_geometry",
    name="Right-angled triangle: side, gradient, inclination, angles, parallel, "
    "area, circumcentre",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("SL", "side"),
        _step("m_SN", "gradient"),
        _angle("theta", "inclination"),
        _step("m_LN", "angle_n"),
        _angle("angle_N", "angle_n"),
        _step("par_line", "parallel"),
        _step("LN", "area"),
        _step("area", "area"),
        _step("P_x", "centre"),
        _step("P_y", "centre"),
        _angle("angle_P", "angle_p"),
    ],
    # the paper's 20 marks are 11 engine-graded; the anchor's marks are checked
    # against the verifier's total, so it records none
    corpus_anchor=CorpusAnchor(paper="2023 Nov P2", question="3"),
)
