"""
Analytical geometry — ``circle_tangents_apex`` (2025 Nov P2 4, 21 marks).

A circle with centre M(p; q) cuts the x-axis at A (left) and B (right). The line
through M parallel to the y-axis cuts the x-axis at D, the circle at its lowest
point E (printed by its coordinates) and goes on down to C, where the tangents at
A and B meet. AD is printed as (q − k) units. Asked, in the source's order:

    p           read off E's x                                          (1)
    q           a show-that: ME = q − y_E (radii), MD = q, AD = q − k;
                Pythagoras in AMD gives a quadratic in q, one root fits  (4)
    circle      (x − p)² + (y − q)² = r², with r = ME                   (2)
    translate   the circle moved along the x-axis: the gap left between
                it and the y-axis                                        (1)
    intercepts  A and B: y = 0 in the circle's equation                 (3)
    tangent     the tangent at B: m_MB, the perpendicular m_BC, then c  (4)
    apex        C: the tangent at x = p                                 (2)
    angle       AĈB = β − α, the inclinations of AC and BC              (4)

**The method is the model.** The generator draws the figure and replays
``model()``'s moves through ``content.steps.lines`` and ``content.steps.circle``.

**The draw.** A Pythagorean triple sets the figure: AD = a (the half-chord), MD =
q and MA = r, from 3-4-5, 6-8-10 and 5-12-13 either way round (a > q puts C
nearer, an acute AĈB; q > a, the source's case, an obtuse one). Then E = (p;
q − r) and k = q − a, so AD = (q − k) may read q − 1, q + 2 and so on. The
show-that's other root is checked to be no real figure (q ≤ 0, AD ≤ 0 or r ≤ 0),
which ``centre_height`` raises on otherwise. p is drawn from −20 to 20 and the
translation from 1 to 4 units, left or right; rejected when the moved circle
still meets the y-axis, where "the minimum distance" is 0 and nothing to find.
C = (p; −a²/q) can be a fraction, as in the source.

Engine-graded: p, the equation, the gap, A's and B's x, m_MB, m_BC, the tangent,
C's two coordinates and AĈB (11 of 21). The show-that and the working are
hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import circle, lines
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = {**lines.OPS, **circle.OPS}
# (AD, MD, MA): the half-chord, the centre's height and the radius
TRIPLES = ((3, 4, 5), (4, 3, 5), (6, 8, 10), (8, 6, 10), (5, 12, 13), (12, 5, 13))


class NoCleanInstanceError(RuntimeError):
    """The draw found no figure that meets the constraints in the docstring."""


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` while the
    generator replays them)."""
    return (
        Ask(
            "p",
            (Move("coords", {"point": "E"}, {"p": r["p"], "E_y": r["E_y"]}),),
            answers=("p",),
        ),
        Ask(
            "q",
            (Move("centre_height", {"below": "E_y", "k": "k"}, {"q": r["q"]}),),
            answers=(),
        ),
        Ask(
            "circle",
            (
                Move("point", {"x": "p", "y": "q"}, {"M": r["M"]}),
                Move(
                    "distance_sq", {"p": "M", "q": "E"}, {"radius_sq": r["radius_sq"]}
                ),
                Move(
                    "write_circle",
                    {"centre": "M", "radius_sq": "radius_sq"},
                    {"circle": r["circle"]},
                ),
            ),
            answers=("circle",),
        ),
        Ask(
            "translate",
            (
                Move("radius", {"radius_sq": "radius_sq"}, {"radius": r["radius"]}),
                Move(
                    "shift_gap",
                    {"centre_x": "p", "radius": "radius", "shift": "shift"},
                    {"gap": r["gap"]},
                ),
            ),
            answers=("gap",),
        ),
        Ask(
            "intercepts",
            (
                Move(
                    "meets_line",
                    {"circle": "circle", "m": "zero", "c": "zero"},
                    {"xs": r["xs"]},
                ),
                Move("pick_x", {"xs": "xs", "side": "left"}, {"A_x": r["A_x"]}),
                Move("pick_x", {"xs": "xs", "side": "right"}, {"B_x": r["B_x"]}),
            ),
            answers=("A_x", "B_x"),
        ),
        Ask(
            "tangent",
            (
                Move("point", {"x": "B_x", "y": "zero"}, {"B": r["B"]}),
                Move("gradient", {"p": "M", "q": "B"}, {"m_MB": r["m_MB"]}),
                Move("perpendicular", {"m": "m_MB"}, {"m_BC": r["m_BC"]}),
                Move("intercept", {"m": "m_BC", "point": "B"}, {"c_BC": r["c_BC"]}),
                Move("line", {"m": "m_BC", "c": "c_BC"}, {"tangent": r["tangent"]}),
            ),
            answers=("m_MB", "m_BC", "tangent"),
        ),
        Ask(
            "apex",
            (
                Move(
                    "on_line_at",
                    {"m": "m_BC", "c": "c_BC", "x": "p"},
                    {"C_x": r["C_x"], "C_y": r["C_y"]},
                ),
            ),
            answers=("C_x", "C_y"),
        ),
        Ask(
            "angle",
            (
                Move("inclination", {"m": "m_BC"}, {"alpha": r["alpha"]}),
                Move("point", {"x": "A_x", "y": "zero"}, {"A": r["A"]}),
                Move("point", {"x": "C_x", "y": "C_y"}, {"C": r["C"]}),
                Move("gradient", {"p": "A", "q": "C"}, {"m_AC": r["m_AC"]}),
                Move("inclination", {"m": "m_AC"}, {"beta": r["beta"]}),
                Move(
                    "apex_angle",
                    {"alpha": "alpha", "beta": "beta"},
                    {"angle_C": r["angle_C"]},
                ),
            ),
            answers=("angle_C",),
        ),
    )


def _givens(p: dict) -> dict:
    return {
        "E": p["E"],
        "k": p["k"],
        "shift": p["shift"],
        "zero": 0,
        "left": "left",
        "right": "right",
    }


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: E, AD's k and the translation, one
    ask per part in the paper's order."""
    return ProblemModel(
        problem_id="circle_tangents_apex",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    for _ in range(1000):
        a, q, r = rng.choice(TRIPLES)
        p = rng.randint(-20, 20)
        shift = rng.choice((-1, 1)) * rng.randint(1, 4)
        if abs(p + shift) - r < 1:
            continue  # the moved circle still meets the y-axis
        drawn = {"E": (p, q - r), "k": q - a, "shift": shift}
        blank = ProblemModel(
            "circle_tangents_apex",
            _givens(drawn),
            _asks(defaultdict(lambda: None)),  # results come from the replay
        )
        return {**drawn, "AD": a, **replay(blank, OPS)}
    raise NoCleanInstanceError("circle_tangents_apex: no clean instance")


def _step(key: str, part: str, kind: str = "symbolic_equality", **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **extra}


circle_tangents_apex = Problem(
    id="circle_tangents_apex",
    type_id="analytic_geometry",
    name="Circle cut by the x-axis: centre from a half-chord, equation, translated "
    "gap, intercepts, tangent, where the tangents meet, the angle there",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("p", "p"),
        _step("circle", "circle"),
        _step("gap", "translate"),
        _step("A_x", "intercepts"),
        _step("B_x", "intercepts"),
        _step("m_MB", "tangent"),
        _step("m_BC", "tangent"),
        _step("tangent", "tangent"),
        _step("C_x", "apex"),
        _step("C_y", "apex"),
        _step("angle_C", "angle", "numeric_equality", tolerance=0.05),
    ],
    # the paper's 21 marks are 11 engine-graded
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="4", marks=21),
)
