"""
Functions & Graphs — ``log_graph_and_inverse``: f(x) = log_a x with a > 1, and its
inverse (2024 May/June P1 Q5, with the inequality of 2021 Nov P1 6.2).

Printed: f(x) = log_a x through P(a^t; t), with f⁻¹ and y = x drawn. P′ is P's image
in y = x, R is f⁻¹'s y-intercept, and T is the point of f level with R:

    image       P′ = (t; a^t)                                                  (2)
    base        t = log_a P, so a^t = P                                        (2)
    inverse     x = log_a y, so y = a^x                                        (2)
    inequality  the x for which f(x) is between two whole numbers              (2)
    area        triangle RTP′: T = (a; 1), RT = a level with the x-axis, and P′ is
                a^t − 1 above it                                               (4)

**The draw.** a is 2 to 5 and t is 2 or more, with a^t at most 27: past that the figure
squeezes R and T onto the x-axis. Not t = 1, where P is T and a is printed. The
inequality runs from −1, −2 or −3 to 1, 2 or 3, each end open or closed (the source's
is −1 to 2, closed). The 2024 source has a = 2 and t = 2, where T is straight below P′;
elsewhere it is not, and the height is still measured straight down to RT's line.

Engine-graded: the coordinates of P′, a, f⁻¹, the x-values and the area (1 each). The
rest of the working is hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import exponential, exponents, lines, logs
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = {
    **{name: exponential.OPS[name] for name in ("swap", "image_of")},
    **{name: lines.OPS[name] for name in ("coords", "triangle_area")},
    "vertical_distance": exponential.OPS["vertical_distance"],
    "power": exponents.OPS["power"],
    **logs.OPS,
}
_ID = "log_graph_and_inverse"
P_LIMIT = 27

# (a, t): P = (a^t; t) on the figure
POINTS = tuple((a, t) for a in range(2, 6) for t in range(2, 5) if a**t <= P_LIMIT)
LOW, HIGH = (-1, -2, -3), (1, 2, 3)


def _gen(rng: random.Random) -> dict:
    between = sympy.Interval(
        rng.choice(LOW), rng.choice(HIGH), rng.random() < 0.5, rng.random() < 0.5
    )
    return drawn(*rng.choice(POINTS), between)


def drawn(a: int, t: int, between: sympy.Interval) -> dict:
    """The params for f = log_a x through (a^t; t) and the values f(x) is between. Only
    what is printed is kept, and the answers are worked out from it by the model."""
    p = {"P": (a**t, t), "between": between}
    return {**p, **replay(_built(p, defaultdict(lambda: None)), OPS)}


def _built(p: dict, r) -> ProblemModel:
    def move(op: str, *names: str, **inputs) -> Move:
        return Move(op, inputs, {n: r[n] for n in names})

    asks = (
        Ask(
            "image",
            (
                move("swap", "image", point="P"),
                move("coords", "image_x", "image_y", point="image"),
            ),
            ("image_x", "image_y"),
        ),
        Ask(
            "base",
            (
                move(
                    "exponential_form",
                    "form",
                    base=sympy.Symbol("a"),
                    value="P_y",
                    of="P_x",
                ),
                move("base_of", "a", of="P_x", value="P_y"),
            ),
            ("a",),
        ),
        # x = log_a y once x and y are swapped
        Ask(
            "inverse",
            (move("to_power", "f_inv", base="a", letter="letter"),),
            ("f_inv",),
            {"letter": "x"},
        ),
        # f(x) = c at x = a^c, and f rises
        Ask(
            "inequality",
            (move("image_of", "xs", f="f_inv", domain="between"),),
            ("xs",),
            {"between": p["between"]},
        ),
        Ask(
            "area",
            (
                move("power", "T_x", base="a", exponent=1),
                move("vertical_distance", "height", y1="image_y", y2=1),
                move("triangle_area", "area", base="T_x", height="height"),
            ),
            ("area",),
        ),
    )
    x, y = p["P"]
    return ProblemModel(_ID, {"P": p["P"], "P_x": x, "P_y": y}, asks)


def model(p: dict) -> ProblemModel:
    """The printed point, then the five asks, worked forwards from it."""
    return _built(p, p)


def source_params() -> dict:
    """The sources' numbers: f through (4; 2) (2024 May/June), −1 ≤ f(x) ≤ 2 (2021
    Nov)."""
    return drawn(2, 2, sympy.Interval(-1, 2))


def _step(key: str, part: str, asks: str, pad: str, **more) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
        "asks": asks,
        "pad": pad,
        **more,
    }


log_graph_and_inverse = Problem(
    id=_ID,
    type_id=_ID,
    name="A log graph, its inverse and a triangle between them",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("image_x", "image", "the $x$-coordinate of $P'$", "number"),
        _step("image_y", "image", "the $y$-coordinate of $P'$", "number"),
        _step("a", "base", "$a$", "number"),
        _step("f_inv", "inverse", "$y$", "expression", letters="x"),
        {
            "kind": "set_solution",
            "marks_possible": 1,
            "param_key": "xs",
            "part": "inequality",
            "pad": "interval",
            "letters": "x",
        },
        _step("area", "area", "the area", "number"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 May/June P1", question="5"),
)
