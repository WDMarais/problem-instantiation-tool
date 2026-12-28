"""
``whole_number_part_rounded`` (Cambridge 0580 2025 Specimen P1 1(a) to 1(c), 1 mark
each): a total and a part of it, both whole numbers in the tens of thousands;
asked, the rest of the total, the part written in words, and the part rounded to the
nearest 10, 100 or 1000.

The method: total − part; the thousands read as a number, then the hundreds, tens
and units; the multiple of the place on each side of the part,
and the nearer one (halfway goes up).

**Marks**: B1 each, engine-graded, the numbers exact. In words, "and", commas and
hyphens are optional but the spelling must be right (a ``number_words`` step).

**The draw.** The total is a whole number of thousands from 12 000 to 50 000 (the
source: 20 000) and the part any whole number from 10 001 up to it (the source:
17 875), so the part keeps the source's five digits. The place is 10, 100 or 1000
(the source: 100). A part already a multiple of the place is kept at its natural
rate: rounding leaves it as it is, and the memo says so.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

THOUSANDS = range(12, 51)
PART_FROM = 10_001
PLACES = (10, 100, 1000)


def round_to(n: int, place: int) -> int:
    """``n`` to the nearest multiple of ``place``, halfway up."""
    return (n + place // 2) // place * place


def _gen(rng: random.Random) -> dict:
    total = 1000 * rng.choice(THOUSANDS)
    part = rng.randrange(PART_FROM, total)
    place = rng.choice(PLACES)
    return {
        "total": total,
        "part": part,
        "place": place,
        "rest": total - part,
        "rounded": round_to(part, place),
    }


whole_number_part_rounded = Problem(
    id="whole_number_part_rounded",
    type_id="whole_number_part_rounded",
    name="A whole number: what is left of a total, in words, and rounding",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "rest",
            "require_exact_form": True,
            "part": "rest",
            "pad": "number",
        },
        {
            "kind": "number_words",
            "marks_possible": 1,
            "param_key": "part",
            "part": "words",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "rounded",
            "require_exact_form": True,
            "part": "rounded",
            "pad": "number",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="1", marks=3
    ),
)
