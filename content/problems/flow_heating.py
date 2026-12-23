"""
``flow_heating`` (practice on Cambridge 0625 2026 May/June P42 3(a), 6 marks):
water is heated as it flows through a heater at a rate (m³/min) for a time
(min), entering at one temperature and leaving at a higher one. The same three
parts on one stem as ``shower_heating``: show the mass (ρ × rate × time), the
energy (E = mcΔθ), the power (P = E / t, t in seconds).

``shower_heating`` over more settings than the source's: the same generator,
verifier, parts and card, the givens' ranges going with the heater. The paper
slot keeps ``shower_heating`` (the source's setting only). Every setting gives
the flow in m³/min and the time in minutes, as the source does, so the one
conversion stays the power's minutes to seconds.

**Accuracy and marks** as ``shower_heating``: the mass hand-marked as a show-that
(2), the energy and the power ``rounded_equality`` to 2 sf by 0625's rule (2
each), the power carried forward from the student's energy.

**The draw.** A setting, uniformly (the user, 2026-12-21), then each given from
its grid; ρ and c are water's in every setting. Each range is the heater's real
one, from makers' data sheets (power ≈ 0.07 kW per litre a minute per degree):

- shower (the source's): 0.0020 to 0.0099 m³/min for 2 to 9 minutes, in at 5 to
  25 °C and out at 30 to 50 °C;
- tap heater: an electric heater under a kitchen sink, 0.0020 to 0.0040 m³/min
  in steps of 0.0001 (a tap's 2 to 4 litres a minute) for 1 to 5 minutes, in at
  10 to 20 °C and out at 35 to 45 °C: about 2 to 10 kW, as such heaters are
  rated;
- combi boiler: a gas boiler heating a home's hot water, 0.0090 to 0.013 m³/min
  in steps of 0.001 (9 to 13 litres a minute, a 25 to 35 kW boiler's flow at a
  35 °C rise; whole litres, so the rate prints to 2 sf as the source's does) for
  2 to 9 minutes, in at 5 to 15 °C and out at 40 to 50 °C;
- pool heater: 0.12 to 0.30 m³/min (about 30 to 80 US gallons a minute, inside
  pool heaters' 30 to 120) for 10 to 60 minutes in steps of 5, in at 24 to 27 °C
  and out at 28 to 30 °C (a pass warms the water a few degrees): about 8 to
  130 kW.

The four givens are drawn independently, so a draw may pair a tap heater's
lowest flow with its largest rise; the power stays within a factor of two or so
of a real heater's. Every draw heats the water; nothing is rejected.
"""

from __future__ import annotations

from content.problems.shower_heating import SHOWER, UNITS, gen_in, shower_heating
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem

TAP_HEATER = Setting(
    "tap heater",
    {
        "rate": Grid("0.0020", "0.0040", "0.0001"),
        "minutes": Grid(1, 5),
        "t_in": Grid(10, 20),
        "t_out": Grid(35, 45),
    },
    UNITS,
)
COMBI_BOILER = Setting(
    "combi boiler",
    {
        "rate": Grid("0.009", "0.013", "0.001"),
        "minutes": Grid(2, 9),
        "t_in": Grid(5, 15),
        "t_out": Grid(40, 50),
    },
    UNITS,
)
POOL_HEATER = Setting(
    "pool heater",
    {
        "rate": Grid("0.12", "0.30", "0.01"),
        "minutes": Grid(10, 60, 5),
        "t_in": Grid(24, 27),
        "t_out": Grid(28, 30),
    },
    UNITS,
)
SETTINGS = (SHOWER, TAP_HEATER, COMBI_BOILER, POOL_HEATER)


flow_heating = Problem(
    id="flow_heating",
    type_id="flow_heating",
    name="Water heated as it flows: mass, energy and power, in several settings",
    artifact_type="practice",
    problem_spec=gen_in(SETTINGS),
    verifier_spec=shower_heating.verifier_spec,
    corpus_anchor=shower_heating.corpus_anchor,
)
