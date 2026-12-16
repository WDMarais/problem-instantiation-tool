"""
``grouped_mean_estimate`` (Cambridge 0580 2025 Specimen P4 12, 4 marks): the
heights of 100 students in a table of four classes of unequal width; asked, an
estimate of the mean.

The method: each class's mid-value stands for its members, so the estimate is
Σ f × mid-value ÷ Σ f.

**Accuracy.** The total is always 100 and every mid-value a multiple of 2.5, so
the estimate is a terminating decimal (at most 3 dp: the source's 160.375). It is
exact, so it is graded exactly, as the mark scheme gives it.

**Marks**, all engine-graded on the one answer, as the source's M1 M1 M1 A1 (the
mid-values, Σfx, ÷ 100, the answer): a correct estimate earns them all.

**The draw.** Four classes, as the source. The first boundary is 90 to 140 cm in
tens and each width 5 to 50 cm in fives (the source: 100, then 50, 10, 5 and 20),
so a mid-value ends in .5 whenever a width is an odd multiple of 5, at its
natural rate. The top boundary stays at most 200 cm, a student's height: a draw
past it is redrawn. The four frequencies are positive and sum to 100 (the source:
7, 30, 41, 22), drawn as cut points of 1 to 99.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

TOTAL = 100
FIRST_BOUNDARIES = range(90, 141, 10)
WIDTHS = range(5, 51, 5)
TALLEST = 200
CLASSES = 4


def mid_values(bounds: list[int]) -> list[sympy.Rational]:
    return [sympy.Rational(a + b, 2) for a, b in zip(bounds, bounds[1:])]


def answers(bounds: list[int], freqs: list[int]) -> dict:
    """The exact answers: Σfx and the estimated mean."""
    sum_fx = sum(f * m for f, m in zip(freqs, mid_values(bounds)))
    return {"sum_fx": sum_fx, "mean": sum_fx / sum(freqs)}


def _gen(rng: random.Random) -> dict:
    while True:
        bounds = [rng.choice(FIRST_BOUNDARIES)]
        for _ in range(CLASSES):
            bounds.append(bounds[-1] + rng.choice(WIDTHS))
        if bounds[-1] <= TALLEST:
            break
    cuts = sorted(rng.sample(range(1, TOTAL), CLASSES - 1))
    freqs = [b - a for a, b in zip([0, *cuts], [*cuts, TOTAL])]
    return {"bounds": bounds, "freqs": freqs} | answers(bounds, freqs)


grouped_mean_estimate = Problem(
    id="grouped_mean_estimate",
    type_id="grouped_mean_estimate",
    name="Estimated mean from a grouped table of unequal classes",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "numeric_equality",
            "marks_possible": 4,
            "param_key": "mean",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="12", marks=4
    ),
)
