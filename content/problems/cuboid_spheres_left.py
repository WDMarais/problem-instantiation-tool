"""
``cuboid_spheres_left`` (Cambridge 0580 2025 Specimen P4 6, 4 marks): a solid
metal cuboid of known volume; asked, (a) its height from the sides of its base,
then (b) the volume of metal left over when it is melted and cast into a number
of equal spheres.

The method: (a) l × w × h = V, so h = V ÷ lw; (b) n spheres take
n × ⁴⁄₃πr³, and what is left is V minus that.

**Accuracy.** The height is exact (a whole number). The volume left over is
``rounded_equality`` to 3 sf, Cambridge's default; the exact value (in π) typed
in passes too.

**Marks**, all engine-graded, one step per part: the height (M1 and A1) and the
volume left (M1 and A1); a correct answer earns its part's M1.

**The draw.** The base is whole centimetres, 4 to 15 each way, and the height
2 to 12 cm (the source: 10 by 12 and 5), so the volume is their product and the
height divides out exactly. The radius is to 2 decimal places, 0.20 to 0.99 cm
(the source: 0.45), as the source's decimals. The number of spheres is a
multiple of ten (the source: 1120), any from 10 up to the most that still leaves
metal over. A cuboid too small for ten such spheres has no such count and is
redrawn; that is the only rejection.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

BASE_SIDES = range(4, 16)
HEIGHTS = range(2, 13)
RADIUS_HUNDREDTHS = range(20, 100)  # 0.20 … 0.99 cm


def sphere_volume(radius: sympy.Rational) -> sympy.Expr:
    return sympy.Rational(4, 3) * sympy.pi * radius**3


def most_spheres(volume: int, radius: sympy.Rational) -> int:
    """The most spheres, in tens, that still leave metal over (0 if none)."""
    n = int(sympy.floor(volume / sphere_volume(radius)))
    if n * sphere_volume(radius) >= volume:  # an exact fit leaves nothing
        n -= 1
    return n // 10 * 10


def answers(volume: int, length: int, width: int, count: int, radius) -> dict:
    """The exact answers: the height and the volume left over."""
    spheres = count * sphere_volume(sympy.Rational(radius))
    return {
        "height": sympy.Rational(volume, length * width),
        "spheres_volume": spheres,
        "left": volume - spheres,
    }


def _gen(rng: random.Random) -> dict:
    while True:
        length, width = rng.choice(BASE_SIDES), rng.choice(BASE_SIDES)
        height = rng.choice(HEIGHTS)
        radius = sympy.Rational(rng.choice(RADIUS_HUNDREDTHS), 100)
        volume = length * width * height
        top = most_spheres(volume, radius)
        if top >= 10:
            break
    count = rng.choice(range(10, top + 1, 10))
    drawn = {
        "volume": volume,
        "length": length,
        "width": width,
        "count": count,
        "radius": radius,
    }
    return drawn | answers(**drawn)


def _step(key: str, part: str, marks: int, **extra) -> dict:
    kind = "rounded_equality" if {"sf", "dp"} & set(extra) else "symbolic_equality"
    return {
        "kind": kind,
        "marks_possible": marks,
        "param_key": key,
        "part": part,
    } | extra


cuboid_spheres_left = Problem(
    id="cuboid_spheres_left",
    type_id="cuboid_spheres_left",
    name="Cuboid: its height, then the metal left after casting spheres",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("height", "height", 2),
        _step("left", "left", 2, sf=3),
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="6", marks=4
    ),
)
