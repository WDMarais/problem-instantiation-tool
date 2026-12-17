"""
Graphs — ``lines_region_draw`` (Cambridge 0580 2025 Specimen P4 8, 4 marks).

A grid from 0 to 8 on both axes. (a) Draw a line through the origin, y = mx,
and a line of gradient −1, x + y = c. (b) Three inequalities define a region:
one side of each line and an axis; label it R.

**The method.** y = mx through (0, 0) and a grid point (k, mk); x + y = c
through its intercepts (0, c) and (c, 0). R is the side of each line its
inequality names, bounded by the axis its third inequality names.

**The draw.** m is 1 to 4 and c is 2 to 8: the grid's 8 by 8 is the consumer,
so both intercepts of x + y = c and a whole grid point of y = mx sit on it. R
lies below y = mx and above the x-axis (y ⩾ 0), as in the source, or above
y = mx and right of the y-axis (x ⩾ 0); and on either side of x + y = c. Every
draw leaves R a region of positive area on the grid (``corners`` clips it to
the grid and raises ``EmptyRegionError`` otherwise), so nothing is rejected.

Wholly hand-marked: both parts are drawings on the grid.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

GRID = 8
GRADIENTS = range(1, 5)
CONSTANTS = range(2, GRID + 1)


class EmptyRegionError(ValueError):
    """The inequalities leave no region of positive area on the grid."""


def _clip(poly: list, a, b, c) -> list:
    """The part of ``poly`` where a·x + b·y ⩽ c (Sutherland–Hodgman, exact)."""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        fp = a * p[0] + b * p[1] - c
        fq = a * q[0] + b * q[1] - c
        if fp <= 0:
            out.append(p)
        if fp * fq < 0:
            t = fp / (fp - fq)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return [p for i, p in enumerate(out) if p != out[i - 1]] if out else []


def corners(m: int, c: int, below: bool, beyond: bool) -> list:
    """R's corners on the grid, anticlockwise from the grid's own corners: the
    grid clipped to each of the three half-planes. Raises ``EmptyRegionError``
    if nothing of positive area is left."""
    z = sympy.Integer
    poly = [(z(0), z(0)), (z(GRID), z(0)), (z(GRID), z(GRID)), (z(0), z(GRID))]
    if below:  # y ⩽ mx, y ⩾ 0
        planes = [(-m, 1, 0), (0, -1, 0)]
    else:  # y ⩾ mx, x ⩾ 0
        planes = [(m, -1, 0), (-1, 0, 0)]
    planes.append((-1, -1, -c) if beyond else (1, 1, c))  # x + y ⩾ c or ⩽ c
    for a, b, k in planes:
        poly = _clip(poly, a, b, k)
    area = sum(
        p[0] * q[1] - q[0] * p[1]
        for p, q in zip(poly, poly[1:] + poly[:1], strict=True)
    )
    if len(poly) < 3 or area <= 0:
        raise EmptyRegionError(f"m={m}, c={c}, below={below}, beyond={beyond}")
    return poly


def _gen(rng: random.Random) -> dict:
    m = rng.choice(GRADIENTS)
    c = rng.choice(CONSTANTS)
    below = rng.random() < 0.5
    beyond = rng.random() < 0.5
    k = GRID // m  # the furthest whole grid point (k, mk) on y = mx
    return {
        "m": m,
        "c": c,
        "below": below,
        "beyond": beyond,
        "through": (k, m * k),
        "corners": corners(m, c, below, beyond),
    }


lines_region_draw = Problem(
    id="lines_region_draw",
    type_id="lines_region_draw",
    name="Draw two lines on a grid and label the region three inequalities define",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="8", marks=4
    ),
)
