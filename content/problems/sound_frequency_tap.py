"""
``sound_frequency_tap`` (0625 2026 May/June P42 7(b)): complete a sentence on the
frequencies of sound, a frequency from six.

The method is one recall: a healthy human hears from about 20 Hz to 20 kHz, and
ultrasound is sound above 20 kHz (the 0625 syllabus (2026-2028) 3.4 core 3 and
9). The draw is the sentence: the source's definition of ultrasound, or either
end of the range of hearing. The six options run in rising order, as on a scale,
the same for every sentence. Every draw is well posed. One mark.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# rising, a factor of ten apart
OPTIONS = ("2 Hz", "20 Hz", "200 Hz", "2 kHz", "20 kHz", "200 kHz")
# (key): the words before the gap, after it, and the frequency that fills it
SENTENCES = {
    "ultrasound": ("Ultrasound is sound with a frequency higher than", ".", "20 kHz"),
    "top": (
        "A healthy human can hear sounds from about 20 Hz up to about",
        ".",
        "20 kHz",
    ),
    "bottom": (
        "A healthy human can hear sounds from about",
        "up to about 20 kHz.",
        "20 Hz",
    ),
}


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(SENTENCES))
    answer = SENTENCES[key][2]
    return {
        "sentence": key,
        "blanks": [{"options": list(OPTIONS), "accepted": [answer]}],
    }


sound_frequency_tap = Problem(
    id="sound_frequency_tap",
    type_id="sound_frequency_tap",
    name="Complete: the frequencies of hearing and of ultrasound",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="7(b)", marks=1
    ),
)
