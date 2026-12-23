"""
``vector_definition_tap`` (0625 2026 May/June P42 1(b)(i)): complete a sentence
on what a vector has that a scalar lacks, a word from four.

The method is one recall: a vector has magnitude and direction, a scalar
magnitude only (the 0625 syllabus (2026-2028) 1.1 supplement 4). The draw is the
sentence, the source's vector ("magnitude and …") or its scalar mirror
("magnitude but no …"), whose missing word is the same, and the order of the
four options. Every draw is well posed. One mark, for the one word.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): the words before the gap and after it
SENTENCES = {
    "vector": ("A vector quantity has magnitude (size) and", "."),
    "scalar": ("A scalar quantity has magnitude (size) but no", "."),
}
ANSWER = "direction"
OPTIONS = (ANSWER, "mass", "speed", "unit")


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(SENTENCES))
    options = list(OPTIONS)
    rng.shuffle(options)
    return {"sentence": key, "blanks": [{"options": options, "accepted": [ANSWER]}]}


vector_definition_tap = Problem(
    id="vector_definition_tap",
    type_id="vector_definition_tap",
    name="Complete: what a vector has that a scalar lacks",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="1(b)(i)", marks=1
    ),
)
