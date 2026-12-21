"""
``space_timescale_match`` (0625 2026 May/June P42 11(a)): four events in the Solar
System and four times; one pair is printed matched, and the student matches each
of the other three events to its time.

The method is recall, one event at a time: the Earth spins once in about 24 hours,
orbits the Sun in about 365 days, the Moon orbits the Earth in about a month (the
0625 syllabus, 6.1.1), and light crosses from the Sun to the Earth in about 8.3
minutes (1.5 × 10¹¹ m at 3.0 × 10⁸ m/s, the calculation of the syllabus's 6.1.2).

The draw: which pair is given, the order of the other three, and the order of the
times. Every draw is well posed; nothing is rejected. Marked as the source marks it:
B2 for all three, B1 for one or two.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# event → (the words, the time it takes)
EVENTS = {
    "spin": ("the Earth to spin once on its axis", "24 hours"),
    "orbit": ("the Earth to orbit the Sun once", "365 days"),
    "moon": ("the Moon to orbit the Earth once", "1 month"),
    "light": ("light to travel from the Sun to the Earth", "8.3 minutes"),
}


def _gen(rng: random.Random) -> dict:
    keys = list(EVENTS)
    rng.shuffle(keys)
    given, rows = keys[0], keys[1:]
    times = [t for _, t in EVENTS.values()]
    rng.shuffle(times)
    return {
        "given": given,
        "rows": rows,
        "blanks": [{"options": times, "accepted": [EVENTS[k][1]]} for k in rows],
    }


space_timescale_match = Problem(
    id="space_timescale_match",
    type_id="space_timescale_match",
    name="Match Earth, Moon and Sun events to the time each takes",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 2, "thresholds": [1, 3]},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="11(a)", marks=2
    ),
)
