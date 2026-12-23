"""
``force_from_momentum`` (practice on Cambridge 0625 2026 May/June P42 4(b)(i), 2
marks): something of mass m moving at v m/s comes to rest t after it first
touches what stops it; asked, the resultant force on it while it stops. The mass
and the time are given in the setting's own units.

``impulse_resultant_force`` over more settings than the source's: the same
generator, template and marks, the givens' magnitudes and units going with the
setting. The paper slot keeps ``impulse_resultant_force`` (the source's setting
only).

The method: the mass in kg where it is given in g or tonnes, or the time in s
where it is given in ms (at most one of the two in any setting), then
F = Δp / t = mv / t.

**Accuracy and marks** as ``impulse_resultant_force``: ``rounded_equality`` to
2 sf by 0625's rule, one step of 2 marks (C1 and A2).

**The draw.** A setting, uniformly (the user, 2026-12-21), then each given from
its grid. The ranges are the situation's real ones, checked against physics
teaching pages, crash-test and berthing literature and sports-science write-ups:

- landing (the source's): a student of 40 to 90 kg at 1.0 to 9.9 m/s, stopping in
  0.10 to 0.99 s;
- cricket ball caught: 140 to 165 g (a men's ball is about 156 to 163 g; lighter
  for women and juniors) at 10 to 35 m/s (a fast bowl is about 28 m/s), stopped in
  0.05 to 0.20 s (a stiff palm about 0.05 s; hands drawn back, longer);
- car crash test: 800 to 2000 kg (steps of 10) at 8.0 to 16.0 m/s (the 30 to
  57 km/h of rigid-barrier tests), stopped in 0.06 to 0.12 s (about 2d/v for
  half a metre of crush; steps of 0.01);
- ship berthing: 1000 to 20 000 tonnes (steps of 100) at 0.10 to 0.30 m/s (a
  berthing speed), stopped by fenders in 5 to 20 s ("several seconds" for the
  load on a fender);
- hammer on a nail: a head of 0.30 to 0.70 kg (steps of 0.05) at 3.0 to
  10.0 m/s, stopped in 1.0 to 5.0 ms (impacts of a few milliseconds).

The mass, speed and time are drawn independently, so a draw may pair a light car
with the slowest stop; the force stays within a few times a real one. Nothing is
rejected.
"""

from __future__ import annotations

from content.problems.impulse_resultant_force import (
    LANDING,
    gen_in,
    impulse_resultant_force,
)
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem

CRICKET_CATCH = Setting(
    "cricket catch",
    {"m": Grid(140, 165), "v": Grid(10, 35), "t": Grid("0.05", "0.20", "0.01")},
    {"m": "g", "v": "m/s", "t": "s"},
)
CRASH_TEST = Setting(
    "crash test",
    {
        "m": Grid(800, 2000, 10),
        "v": Grid("8.0", "16.0", "0.1"),
        "t": Grid("0.06", "0.12", "0.01"),
    },
    {"m": "kg", "v": "m/s", "t": "s"},
)
SHIP_BERTHING = Setting(
    "ship berthing",
    {
        "m": Grid(1000, 20_000, 100),
        "v": Grid("0.10", "0.30", "0.01"),
        "t": Grid(5, 20),
    },
    {"m": "t", "v": "m/s", "t": "s"},
)
HAMMER = Setting(
    "hammer",
    {
        "m": Grid("0.30", "0.70", "0.05"),
        "v": Grid("3.0", "10.0", "0.1"),
        "t": Grid("1.0", "5.0", "0.1"),
    },
    {"m": "kg", "v": "m/s", "t": "ms"},
)
SETTINGS = (LANDING, CRICKET_CATCH, CRASH_TEST, SHIP_BERTHING, HAMMER)


force_from_momentum = Problem(
    id="force_from_momentum",
    type_id="force_from_momentum",
    name="The force from a change of momentum, in several settings",
    artifact_type="practice",
    problem_spec=gen_in(SETTINGS),
    verifier_spec=impulse_resultant_force.verifier_spec,
    corpus_anchor=impulse_resultant_force.corpus_anchor,
)
