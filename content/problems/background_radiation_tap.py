"""
``background_radiation_tap`` (0625 2026 May/June P42 9(b)): complete a sentence
naming background radiation, a word from four.

The method is one recall: the ionising radiation always present around us, from
natural and artificial sources, is background radiation, and it is what a
detector counts with no source nearby (the 0625 syllabus (2026-2028) 5.2.1 core 1
and supplement 5). The draw is the sentence, the source's definition or the
detector's count, and the order of the options. Every draw is well posed. One
mark.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): the words before the gap and after it
SENTENCES = {
    "always": (
        "Ionising radiation that is always present in the environment is called",
        "radiation.",
    ),
    "count": (
        "With no radioactive source nearby, the count rate that a detector still "
        "records is called the",
        "count rate.",
    ),
}
ANSWER = "background"
OPTIONS = (ANSWER, "corrected", "alpha", "infrared")


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(SENTENCES))
    options = list(OPTIONS)
    rng.shuffle(options)
    return {"sentence": key, "blanks": [{"options": options, "accepted": [ANSWER]}]}


background_radiation_tap = Problem(
    id="background_radiation_tap",
    type_id="background_radiation_tap",
    name="Complete: the name of the radiation always around us",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="9(b)", marks=1
    ),
)
