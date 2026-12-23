"""
``charge_current_time`` (Cambridge 0625 2026 May/June P42 8(b)(iii), 2 marks): the
current in a lamp is I A; asked, the charge through it in t s.

The method: Q = It.

**Accuracy.** The charge is ``rounded_equality`` to 2 sf, as the mark scheme
answers (its 384 C is marked 380).

**Marks**, engine-graded as one step: the formula or substitution (C1) and the
answer (A2); a correct answer earns both.

**The draw.** The source's setting only (``LAMP``): I is 0.10 to 9.9 A to 2 sf
and t 10 to 600 s in whole seconds (the source: 3.2 A and 120 s), a lamp's
current, for up to ten minutes. Nothing is rejected. The same family over other
settings is ``charge_from_current``; this one is the paper slot's.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import sympy

from content.settings import Grid, Setting, pick
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

CURRENTS = tuple(sympy.Rational(n, 100) for n in range(10, 100)) + tuple(
    sympy.Rational(n, 10) for n in range(10, 100)
)  # 0.10 … 0.99 and 1.0 … 9.9 A, each to 2 sf

# what one of each unit a current or a time may be given in is, in A or in s
TO_AMPS = {"A": 1, "mA": sympy.Rational(1, 1000)}
TO_SECONDS = {"s": 1, "ms": sympy.Rational(1, 1000), "min": 60, "h": 3600}


@dataclass(frozen=True)
class TwoFigures:
    """The currents 0.10 to 9.9 to 2 sf: two steps (0.01 below 1, 0.1 from 1),
    which one ``Grid`` cannot hold. Drawn by one ``rng.choice``, as before
    settings."""

    def draw(self, rng: random.Random):
        return rng.choice(CURRENTS)


# the source's setting: a lamp's current (A) for a time in seconds
LAMP = Setting(
    "lamp",
    {"current": TwoFigures(), "t": Grid(10, 600)},
    {"current": "A", "t": "s"},
)


def gen_in(settings: Sequence[Setting]) -> Callable[[random.Random], dict]:
    """The generator over ``settings``: a setting, its current and time in its
    own units, then Q = It in A and s."""

    def _gen(rng: random.Random) -> dict:
        setting = pick(settings, rng)
        given = setting.draw(rng)
        amps = given["current"] * TO_AMPS[setting.units["current"]]
        seconds = given["t"] * TO_SECONDS[setting.units["t"]]
        return {
            "setting": setting.name,
            "current": given["current"],
            "t": given["t"],
            "charge": amps * seconds,
        }

    return _gen


charge_current_time = Problem(
    id="charge_current_time",
    type_id="charge_current_time",
    name="Charge from the current and the time",
    artifact_type="practice",
    problem_spec=gen_in([LAMP]),
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "charge",
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="8(b)(iii)", marks=2
    ),
)
