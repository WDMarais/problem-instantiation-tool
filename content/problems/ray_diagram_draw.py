"""
``ray_diagram_draw`` (0625 2026 May/June P42 6(b)): draw two rays through a
converging lens to find the image of an object.

The source's configuration: a square grid, a converging lens with F marked on both
sides, and an upright object beyond F, so the image is real and inverted. The draw
is the three lengths, in small squares of the grid: the object's distance ``u``, the
focal length ``f`` and the object's ``height``. All three print on the figure, so
the image follows from them. An object at 2F, whose image is its own size, keeps its
natural rate.

What limits the draw is the grid: the object and the image must be on it, the rays
must meet the lens, and the image is at least three squares tall, enough to draw and
to see which way up it is. An object at F or nearer the lens has no real image; that
is another construction, so another family.

Three marks, in the source's shape: any two of the three standard rays, a mark each,
then the image. The rays bend at the lens's centre line, as the mark scheme has it:
bending at one surface only costs a mark.
"""

from __future__ import annotations

import random
from fractions import Fraction

from problem_instantiation_tool.schemas import CorpusAnchor, Problem
from render.ray_diagram import RayDiagramError, checked_image

FOCAL_LENGTHS = range(8, 15)
OBJECT_DISTANCES = range(9, 33)
HEIGHTS = range(4, 13)
MIN_IMAGE_HEIGHT = 3


def _drawable(u: int, f: int, height: int) -> bool:
    try:
        _, drop = checked_image(u, f, height)
    except RayDiagramError:
        return False
    return drop >= MIN_IMAGE_HEIGHT


DRAWS = tuple(
    (u, f, height)
    for f in FOCAL_LENGTHS
    for u in OBJECT_DISTANCES
    for height in HEIGHTS
    if _drawable(u, f, height)
)


def _squares(x: Fraction) -> str:
    """A length in whole squares, "about" where it is not one exactly."""
    n = int(x + Fraction(1, 2))
    return f"{n}" if x == n else f"about {n}"


def points_for(u: int, f: int, height: int) -> list[dict]:
    """The memo's points: any two rays, then the image where they cross."""
    v, drop = checked_image(u, f, height)
    return [
        {
            "points": [
                "A ray from the top of O parallel to the principal axis as far as the "
                "centre line of the lens, then through F on the far side.",
                "A ray from the top of O straight through the centre of the lens, "
                "without bending.",
                "A ray from the top of O through F on the near side as far as the "
                "centre line of the lens, then parallel to the principal axis.",
            ],
            "cap": 2,
        },
        {
            "points": [
                "The image I runs from the principal axis to the point where the rays "
                f"cross, with its arrow pointing down: {_squares(v)} squares from the "
                f"lens and {_squares(drop)} squares tall."
            ],
            "cap": 1,
        },
    ]


def _gen(rng: random.Random) -> dict:
    u, f, height = rng.choice(DRAWS)
    return {"u": u, "f": f, "height": height, "points": points_for(u, f, height)}


ray_diagram_draw = Problem(
    id="ray_diagram_draw",
    type_id="ray_diagram_draw",
    name="Draw rays through a converging lens to find an image",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="6(b)", marks=3
    ),
)
