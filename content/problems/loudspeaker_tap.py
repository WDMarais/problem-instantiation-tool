"""
``loudspeaker_tap`` (0625 2026 May/June P42 7(a)(i)): complete three sentences on
how a loudspeaker makes sound, a word for each gap.

The method is the chain of the magnetic effect of a current (the 0625 syllabus
(2026-2028) 4.5.3 core 3, and 3.4 core 1 on sound from a vibrating source): an
alternating current in the coil makes a changing magnetic field, which pushes
against the field of the permanent magnet, so the coil and cone vibrate and
make the air vibrate, carrying the sound. A mark a gap, as in the source. Each
gap offers four words from the loudspeaker and its circuit; the draw is their
order. Every draw is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# the rows: the words before the gap, after it, the options and the answer
ROWS = (
    (
        "An alternating",
        "in the coil makes a magnetic field that keeps changing.",
        ("current", "resistance", "temperature", "charge"),
        "current",
    ),
    (
        "This field pushes against the field of the",
        ", so the coil and the cone move back and forth.",
        ("magnet", "air", "battery", "wire"),
        "magnet",
    ),
    (
        "The vibrating cone makes the",
        "in front of it vibrate, which carries the energy away as sound.",
        ("air", "magnet", "coil", "current"),
        "air",
    ),
)


def _gen(rng: random.Random) -> dict:
    blanks = []
    for _, _, options, answer in ROWS:
        shown = list(options)
        rng.shuffle(shown)
        blanks.append({"options": shown, "accepted": [answer]})
    return {"blanks": blanks}


loudspeaker_tap = Problem(
    id="loudspeaker_tap",
    type_id="loudspeaker_tap",
    name="Complete how a loudspeaker makes sound",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="7(a)(i)", marks=3
    ),
)
