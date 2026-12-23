"""
``resultant_force_acceleration`` (practice on Cambridge 0625 2026 May/June P42
2(a)(ii), 3 marks): something of mass m kg is pushed or pulled upwards by a force
F N as it leaves the ground; asked, its initial acceleration. g = 9.8 N/kg.

``rocket_resultant_acceleration`` over more settings than the source's: the same
generator, verifier and card, the magnitudes going with what lifts off. The paper
slot keeps ``rocket_resultant_acceleration`` (the source's setting only).

The method: the resultant force is the upward force less the weight, F − mg;
then a = (F − mg) / m. No setting needs a conversion: every mass is in kg.

**Accuracy and marks** as ``rocket_resultant_acceleration``: the resultant force
exact (C1), the acceleration to 2 sf by 0625's rule (2 marks), carried forward
from the student's own resultant force and implying the earlier mark.

**The draw.** A setting, uniformly (the user, 2026-12-21), then the mass and the
force from its grids, redrawn in that setting until the force exceeds the weight
(else nothing lifts off and the question is ill-posed); each range is the
situation's real one:

- rocket (the source's): 1.0 to 9.9 × 10⁴ kg and 1.0 to 9.9 × 10⁵ N, in standard
  form to 2 sf;
- model rocket: 0.080 to 0.250 kg (the airframe and its motor) and 5.0 to 12.0 N
  in steps of 0.5 (motor makers' figures: an average thrust of about 6 N for a C
  motor and 12 N for a D, peaks of 15 to 33 N; a D's largest lift-off mass is
  about 0.23 kg);
- lift: 1000 to 1200 kg (the car and the people in it; steps of 20) and a cable
  tension of 10 000 to 13 000 N (steps of 100); lift makers keep the acceleration
  near 1 to 1.5 m/s², and these draws give up to about 3;
- helicopter: 1100 to 1500 kg (light helicopters' published maximum take-off
  masses, about 1100 to 1500 kg; steps of 50) and a rotor force of 11 000 to
  17 000 N (steps of 500).

The force and the mass are drawn independently, so a draw may pair the lightest
lift with the largest tension: an acceleration a few times the comfortable one,
still a real lift's order.
"""

from __future__ import annotations

from content.problems.rocket_resultant_acceleration import ROCKET, gen_in
from content.problems.rocket_resultant_acceleration import (
    rocket_resultant_acceleration as _source,
)
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem


def _lift_off(name: str, m: Grid, force: Grid) -> Setting:
    return Setting(name, {"m": m, "force": force}, {"m": "kg", "force": "N"})


MODEL_ROCKET = _lift_off(
    "model rocket", Grid("0.080", "0.250", "0.010"), Grid("5.0", "12.0", "0.5")
)
LIFT = _lift_off("lift", Grid(1000, 1200, 20), Grid(10_000, 13_000, 100))
HELICOPTER = _lift_off("helicopter", Grid(1100, 1500, 50), Grid(11_000, 17_000, 500))
SETTINGS = (ROCKET, MODEL_ROCKET, LIFT, HELICOPTER)


resultant_force_acceleration = Problem(
    id="resultant_force_acceleration",
    type_id="resultant_force_acceleration",
    name="Acceleration from a resultant upward force, in several settings",
    artifact_type="practice",
    problem_spec=gen_in(SETTINGS),
    verifier_spec=_source.verifier_spec,
    corpus_anchor=_source.corpus_anchor,
)
