"""
``prism_equilateral_surface`` (Cambridge 0580 2025 Specimen P4 19, 4 marks): a
prism whose cross-section is an equilateral triangle of side s cm, l cm long;
asked, its total surface area.

The method: three rectangles, s by l, and two triangular ends, each
½ × s × s × sin 60°; total 3sl + (√3/2)s².

**Accuracy.** The area is ``rounded_equality`` to 3 sf, Cambridge's default; the
exact value (a surd) typed in passes too.

**Marks**, all engine-graded as one step: the rectangles and the ends (M1 each,
or M3 for the whole sum) and the area (A1); a correct area earns all four.

**The draw.** The side is a whole number of centimetres from 2 to 15 and the
length from 5 to 40 (the source: 6 and 20); they may be equal. Every draw is
well-posed; nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

SIDES = range(2, 16)
LENGTHS = range(5, 41)


def answers(side: int, length: int) -> dict:
    """The exact areas: the three rectangles, the two ends and the total."""
    rectangles = sympy.Integer(3 * side * length)
    ends = sympy.sqrt(3) / 2 * side**2
    return {"rectangles": rectangles, "ends": ends, "area": rectangles + ends}


def _gen(rng: random.Random) -> dict:
    side, length = rng.choice(SIDES), rng.choice(LENGTHS)
    return {"side": side, "length": length} | answers(side, length)


prism_equilateral_surface = Problem(
    id="prism_equilateral_surface",
    type_id="prism_equilateral_surface",
    name="Surface area of a prism with an equilateral cross-section",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "marks_possible": 4,
            "param_key": "area",
            "sf": 3,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="19", marks=4
    ),
)
