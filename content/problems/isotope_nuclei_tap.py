"""
``isotope_nuclei_tap`` (0625 2026 May/June P42 9(a)(i)): complete what the nuclei
of two isotopes of one element share and what differs, a particle for each gap.

The method is one recall: isotopes of an element have the same number of protons
(the same element) and a different number of neutrons (the 0625 syllabus
(2026-2028) 5.1.2 core 5). The source gives its one mark for both together, so
the item does too. The draw is which comes first, the same or the different,
and the order of the three particles offered. Nucleons are not offered: a
different number of nucleons is true of isotopes too, so it would be a second
right answer. Every draw is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

PARTICLES = ("protons", "neutrons", "electrons")
# (key): the rows, each the words before the gap, after it, and its particle
ROWS = {
    "same_first": (
        (
            "The nuclei of two isotopes of an element have the same number of",
            ".",
            "protons",
        ),
        ("They have a different number of", ".", "neutrons"),
    ),
    "different_first": (
        (
            "The nuclei of two isotopes of an element have a different number of",
            ".",
            "neutrons",
        ),
        ("They have the same number of", ".", "protons"),
    ),
}


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(ROWS))
    blanks = []
    for _, _, answer in ROWS[key]:
        options = list(PARTICLES)
        rng.shuffle(options)
        blanks.append({"options": options, "accepted": [answer]})
    return {"order": key, "blanks": blanks}


isotope_nuclei_tap = Problem(
    id="isotope_nuclei_tap",
    type_id="isotope_nuclei_tap",
    name="Complete: what the nuclei of isotopes share and what differs",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 1, "thresholds": [2]},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="9(a)(i)", marks=1
    ),
)
