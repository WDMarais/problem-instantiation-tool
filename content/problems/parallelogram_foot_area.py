"""
Analytical geometry — ``parallelogram_foot_area`` (2025 Nov P2 3, 18 marks).

A triangle PQR is printed by its three vertices; θ is the inclination of QR.
Asked, in the source's order:

    side         the length QR, in simplified surd form                    (2)
    gradient     the gradient of QR                                         (2)
    inclination  θ, from tan θ = m_QR                                       (2)
    line         the equation of QR                                         (2)
    fourth       S, with PQRS a parallelogram: S = P + R − Q                (2)
    foot         T on QR with PT ⊥ QR: m_PT = −1/m_QR, the line PT through
                 P, then where PT meets QR                                  (5)
    area         PQRS's area: QR (the base) times PT (its height)           (3)

**The method is the model.** The generator draws the figure and replays
``model()``'s moves through ``content.steps.lines`` for every answer.

**The draw.** QR runs along a direction (a; b), a and b whole, from 1 to 3 in
size and coprime: R = Q + s·(a; b) with s from 2 to 8, so QR = s√(a² + b²), a
surd (a² + b² is 2, 5, 10 or 13). T = Q + t·(a; b) with t from 1 to s − 1, so T
lies on the segment QR, strictly between its ends, and is a lattice point; P =
T + h·(−b; a) with h from −5 to 5, not 0, so PT ⊥ QR and P is off the line. QR is
never vertical or horizontal (a, b ≠ 0), so it has a gradient, a θ and a
perpendicular. The source's T is QR's midpoint (PQ = PR); here that is one t in
s − 1. Rejected: P, Q or R more than 12 from the origin, which the diagram draws
with its axes. S is not drawn and may lie further out. QR's intercept may be a
fraction.

Engine-graded: QR, m_QR, θ, QR's equation, S's two coordinates, m_PT, PT's
equation, T's two coordinates, PT and the area (12 of 18). The substitutions and
the step that equates the lines are hand-marked.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

from content.steps import lines
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = lines.OPS
_REACH = 12  # the largest |coordinate| of P, Q or R the diagram holds
_DIRECTIONS = tuple(
    (a, b)
    for a in range(-3, 4)
    for b in range(-3, 4)
    if a and b and math.gcd(abs(a), abs(b)) == 1
)


class NoCleanInstanceError(RuntimeError):
    """The draw found no figure that meets the constraints in the docstring."""


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` while the
    generator replays them)."""
    return (
        Ask(
            "side",
            (Move("length", {"p": "Q", "q": "R"}, {"QR": r["QR"]}),),
            answers=("QR",),
        ),
        Ask(
            "gradient",
            (Move("gradient", {"p": "Q", "q": "R"}, {"m_QR": r["m_QR"]}),),
            answers=("m_QR",),
        ),
        Ask(
            "inclination",
            (Move("inclination", {"m": "m_QR"}, {"theta": r["theta"]}),),
            answers=("theta",),
        ),
        Ask(
            "line",
            (
                Move("intercept", {"m": "m_QR", "point": "Q"}, {"c_QR": r["c_QR"]}),
                Move("line", {"m": "m_QR", "c": "c_QR"}, {"line_QR": r["line_QR"]}),
            ),
            answers=("line_QR",),
        ),
        Ask(
            "fourth",
            (
                Move(
                    "opposite_vertex",
                    {"corner": "Q", "p": "P", "q": "R"},
                    {"S_x": r["S_x"], "S_y": r["S_y"]},
                ),
            ),
            answers=("S_x", "S_y"),
        ),
        Ask(
            "foot",
            (
                Move("perpendicular", {"m": "m_QR"}, {"m_PT": r["m_PT"]}),
                Move("intercept", {"m": "m_PT", "point": "P"}, {"c_PT": r["c_PT"]}),
                Move("line", {"m": "m_PT", "c": "c_PT"}, {"line_PT": r["line_PT"]}),
                Move(
                    "meet_coords",
                    {"m1": "m_PT", "c1": "c_PT", "m2": "m_QR", "c2": "c_QR"},
                    {"T_x": r["T_x"], "T_y": r["T_y"]},
                ),
            ),
            answers=("m_PT", "line_PT", "T_x", "T_y"),
        ),
        Ask(
            "area",
            (
                Move("point", {"x": "T_x", "y": "T_y"}, {"T": r["T"]}),
                Move("length", {"p": "P", "q": "T"}, {"PT": r["PT"]}),
                Move(
                    "base_times_height",
                    {"base": "QR", "height": "PT"},
                    {"area": r["area"]},
                ),
            ),
            answers=("PT", "area"),
        ),
    )


def _givens(p: dict) -> dict:
    return {"P": p["P"], "Q": p["Q"], "R": p["R"]}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: the three printed vertices, one ask
    per part in the paper's order. The env is shared, so 3.3 reads 3.2's gradient,
    3.6 3.4's line and 3.7 3.1's QR and 3.6's T."""
    return ProblemModel(
        problem_id="parallelogram_foot_area",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    for _ in range(1000):
        a, b = rng.choice(_DIRECTIONS)
        s = rng.randint(2, 8)
        t = rng.randint(1, s - 1)
        h = rng.choice([k for k in range(-5, 6) if k])
        Q = (rng.randint(-_REACH, _REACH), rng.randint(-_REACH, _REACH))
        R = (Q[0] + s * a, Q[1] + s * b)
        T = (Q[0] + t * a, Q[1] + t * b)
        P = (T[0] - h * b, T[1] + h * a)
        if any(abs(c) > _REACH for c in (*P, *R)):
            continue
        drawn = {"P": P, "Q": Q, "R": R}
        blank = ProblemModel(
            "parallelogram_foot_area",
            _givens(drawn),
            _asks(defaultdict(lambda: None)),  # results come from the replay
        )
        return {**drawn, **replay(blank, OPS)}
    raise NoCleanInstanceError("parallelogram_foot_area: no clean instance")


def _step(key: str, part: str, kind: str = "symbolic_equality", **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **extra}


parallelogram_foot_area = Problem(
    id="parallelogram_foot_area",
    type_id="analytic_geometry",
    name="Triangle to parallelogram: side, gradient, inclination, line, fourth "
    "vertex, foot of the perpendicular, area",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("QR", "side"),
        _step("m_QR", "gradient"),
        _step("theta", "inclination", "numeric_equality", tolerance=0.05),
        _step("line_QR", "line"),
        _step("S_x", "fourth"),
        _step("S_y", "fourth"),
        _step("m_PT", "foot"),
        _step("line_PT", "foot"),
        _step("T_x", "foot"),
        _step("T_y", "foot"),
        _step("PT", "area"),
        _step("area", "area"),
    ],
    # the paper's 18 marks are 12 engine-graded
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="3", marks=18),
)
