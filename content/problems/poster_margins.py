"""
Calculus, optimisation — ``poster_margins`` (2023 Nov P1 9, 6 marks).

Printed: a rectangle ABCD of area P cm² on a page, with AD = x cm. It is a cm from
the left and right edges and b cm from the top and bottom; the figure shows whether
AD runs across the page (the source) or down it. Two parts on the one stem:

    show      the page's area A(x) = (x + 2h)(P/x + 2v), expanded:
              A(x) = 2hP/x + 2v·x + P + 4hv, where h is the margin at the ends of
              AD (a across, b down) and v the other                         (3)
    minimise  the x that makes the page's area least: A′(x) = 2v − 2hP/x²,
              A′(x) = 0, the positive root x = √(hP/v)                      (3)

**The method is the model.** The other side is P/x; each side gains its two
margins; the page's area is their product, expanded (the show-that, whose result is
printed). Then A′, its zeros, and the positive one.

**The draw.** Each margin is 1 to 6 cm (the source's 4 and 3 sit inside), AD
across or down, and the least area at a whole number of cm, x = 5 to 40: the draw
picks the margins and x and sets P = v·x²/h, keeping only a whole P from 100 to
2 000 cm² (the source: 3·24²/4 = 432). A(x) is 2v·x + 2hP/x + const with both
coefficients positive, so its one stationary point on x > 0 is the minimum.
Equal margins (a = b) stay at their natural rate.

Engine-graded: the other side P/x (1 of 3 on the show-that, as the memo's first
mark), A′(x) and x (2 of 3 on the minimise part). The product, its expansion and
setting A′(x) = 0 are hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import cubic, margins
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = {**margins.OPS, **cubic.OPS}
_x = sympy.Symbol("x")

MARGINS = range(1, 7)
XS = range(5, 41)
AREAS = (100, 2000)
DIRECTIONS = ("across", "down")


def _asks(r) -> tuple[Ask, ...]:
    """The two parts, each move's results read from ``r`` by name (``None`` while
    the generator replays them)."""
    return (
        Ask(
            "show",
            (
                Move(
                    "other_side",
                    {"area": "area", "side": "x"},
                    {"other": r["other"]},
                ),
                Move("padded", {"length": "x", "margin": "h"}, {"x_page": r["x_page"]}),
                Move(
                    "padded",
                    {"length": "other", "margin": "v"},
                    {"other_page": r["other_page"]},
                ),
                Move(
                    "product",
                    {"f": "x_page", "g": "other_page"},
                    {"page_area": r["page_area"]},
                ),
            ),
            # a show-that: A(x) is printed, but the other side is the student's
            answers=("other",),
        ),
        Ask(
            "minimise",
            (
                Move("derivative", {"f": "page_area"}, {"derivative": r["derivative"]}),
                Move("zeros", {"f": "derivative"}, {"stationary": r["stationary"]}),
                Move("only_positive", {"roots": "stationary"}, {"best_x": r["best_x"]}),
            ),
            answers=("derivative", "best_x"),
        ),
    )


def _givens(p: dict) -> dict:
    h, v = (p["a"], p["b"]) if p["direction"] == "across" else (p["b"], p["a"])
    return {"area": p["area"], "x": _x, "h": h, "v": v}


def model(params: dict) -> ProblemModel:
    """The drawn page as a problem model: the printed area, AD = x, the margins."""
    return ProblemModel(
        problem_id="poster_margins", givens=_givens(params), asks=_asks(params)
    )


def _draws() -> list[tuple[int, int, int]]:
    """Every (margin at AD's ends, other margin, least-area x) with a whole P in
    range."""
    out = []
    for h in MARGINS:
        for v in MARGINS:
            for x in XS:
                area, rem = divmod(v * x * x, h)
                if rem == 0 and AREAS[0] <= area <= AREAS[1]:
                    out.append((h, v, x))
    return out


DRAWS = _draws()


def _gen(rng: random.Random) -> dict:
    h, v, x = rng.choice(DRAWS)
    direction = rng.choice(DIRECTIONS)
    a, b = (h, v) if direction == "across" else (v, h)
    drawn = {"area": v * x * x // h, "a": a, "b": b, "direction": direction}
    blank = ProblemModel(
        "poster_margins", _givens(drawn), _asks(defaultdict(lambda: None))
    )
    return {**drawn, **replay(blank, OPS)}


def _step(kind: str, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part}


poster_margins = Problem(
    id="poster_margins",
    type_id="poster_margins",
    name="A printed rectangle inside margins: show the page's area, then minimise it",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("symbolic_equality", "other", "show"),
        _step("symbolic_equality", "derivative", "minimise"),
        _step("numeric_equality", "best_x", "minimise"),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="9", marks=6),
)
