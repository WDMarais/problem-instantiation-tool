"""
``shower_heating`` (Cambridge 0625 2026 May/June P42 3(a), 6 marks): water flows
through an electric shower at a rate (m³/min) for a time (min), entering at one
temperature and leaving at a higher one. Three parts on one stem:

    mass    show that the mass of water is m kg       m = ρ × rate × time
    energy  the energy to heat it                     E = mcΔθ
    power   the shower's power                        P = E / t, t in seconds

**Accuracy.** The mass the student shows is printed to 2 sf, as the source prints
its 18 kg, and the energy is worked from that printed mass, as the source's next
part restates it. The energy and the power are ``rounded_equality`` to 2 sf;
the power is carried forward from the student's own energy (ecf), so 7100 W from
an energy rounded to 1.7 × 10⁶ J earns its marks as the mark scheme says.

**Marks.** mass: wholly hand-marked, a show-that (M1 for ρV, A1 for the
substitution). energy: the formula or substitution (C1) and the answer (A2) as
one engine step; power likewise, carried forward.

**The draw.** ρ = 1000 kg/m³ and c = 4200 J/(kg °C), water's (the source's). The
flow rate is 0.0020 to 0.0099 m³/min to 2 sf, the time 2.0 to 9.0 minutes in
whole minutes, printed to 2 sf as the source's 4.0 is (the source: 0.0045 and
4.0); the water enters at 5 to 25 °C and leaves at 30 to 50 °C (the source: 15
and 38). Every draw heats the water; nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem
from problem_instantiation_tool.verifier import rounded_text

DENSITY = 1000  # kg/m³
SHC = 4200  # J/(kg °C)
RATE_TEN_THOUSANDTHS = range(20, 100)  # 0.0020 … 0.0099 m³/min
MINUTES = range(2, 10)
WATER_IN = range(5, 26)
WATER_OUT = range(30, 51)


def answers(rate: sympy.Rational, minutes: int, t_in: int, t_out: int) -> dict:
    """The exact mass, the mass as printed (2 sf), and the energy and power
    worked from the printed mass."""
    mass = DENSITY * rate * minutes
    shown = sympy.Rational(rounded_text(mass, ("sf", 2)))
    energy = shown * SHC * (t_out - t_in)
    seconds = minutes * 60
    return {
        "mass": mass,
        "mass_shown": shown,
        "seconds": seconds,
        "energy": energy,
        "power": energy / seconds,
    }


def _gen(rng: random.Random) -> dict:
    rate = sympy.Rational(rng.choice(RATE_TEN_THOUSANDTHS), 10_000)
    minutes = rng.choice(MINUTES)
    t_in, t_out = rng.choice(WATER_IN), rng.choice(WATER_OUT)
    return {
        "rate": rate,
        "minutes": minutes,
        "t_in": t_in,
        "t_out": t_out,
    } | answers(rate, minutes, t_in, t_out)


shower_heating = Problem(
    id="shower_heating",
    type_id="shower_heating",
    name="An electric shower: the water's mass, the energy and the power",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "energy",
            "sf": 2,
            "part": "energy",
        },
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "power",
            "sf": 2,
            "part": "power",
            "depends_on": [0],
            "symbolic_expr": "step0_result / seconds",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="3(a)", marks=6
    ),
)
