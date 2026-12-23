"""
``impulse_resultant_force`` (Cambridge 0625 2026 May/June P42 4(b)(i), 2 marks):
a student of mass m kg lands at v m/s and comes to rest t s after touching the
ground; asked, the resultant force on the student.

The method: the force is the change of momentum over the time,
F = Δp / t = mv / t.

**Accuracy.** The force is ``rounded_equality`` to 2 sf, as the mark scheme
answers.

**Marks**, engine-graded as one step: the formula or substitution (C1) and the
answer (A2); a correct answer earns both.

**The draw.** m is 40 to 90 kg in whole kilograms, v 1.0 to 9.9 m/s to 2 sf and t
0.10 to 0.99 s to 2 sf (the source: 55 kg, 4.6 m/s, 0.95 s): a landing from a
jump. This is the source's setting only (``LANDING``). Nothing is rejected. The
same family over other settings is ``force_from_momentum``; this one is the paper
slot's.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence

import sympy

from content.settings import Grid, Setting, pick
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# a kilogram and a second in each unit a mass or a time may be given in
TO_KG = {"kg": 1, "g": sympy.Rational(1, 10**3), "t": 10**3}
TO_S = {"s": 1, "ms": sympy.Rational(1, 10**3)}

# the source's setting: a student (kg) landing from a jump (m/s), stopping in s
LANDING = Setting(
    "landing",
    {
        "m": Grid(40, 90),
        "v": Grid("1.0", "9.9", "0.1"),
        "t": Grid("0.10", "0.99", "0.01"),
    },
    {"m": "kg", "v": "m/s", "t": "s"},
)


def gen_in(settings: Sequence[Setting]) -> Callable[[random.Random], dict]:
    """The generator over ``settings``: a setting, its mass, speed and stopping
    time, the mass in kg and the time in s, then F = mv / t."""

    def _gen(rng: random.Random) -> dict:
        setting = pick(settings, rng)
        given = setting.draw(rng)
        m_kg = given["m"] * TO_KG[setting.units["m"]]
        t_s = given["t"] * TO_S[setting.units["t"]]
        return {
            "setting": setting.name,
            "m": given["m"],
            "v": given["v"],
            "t": given["t"],
            "force": m_kg * given["v"] / t_s,
        }

    return _gen


impulse_resultant_force = Problem(
    id="impulse_resultant_force",
    type_id="impulse_resultant_force",
    name="The force from a change of momentum and its time",
    artifact_type="practice",
    problem_spec=gen_in([LANDING]),
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "force",
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="4(b)(i)", marks=2
    ),
)
