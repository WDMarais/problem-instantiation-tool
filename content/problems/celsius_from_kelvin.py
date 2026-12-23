"""
``celsius_from_kelvin`` (practice on Cambridge 0625 2026 May/June P42 2(b)(ii), 1
mark): something is at T K; asked, the temperature in °C.

``kelvin_to_celsius`` over more settings than the source's: the same generator,
template and mark, the temperature's range going with the setting. The paper slot
keeps ``kelvin_to_celsius`` (the source's setting only).

The method: θ = T − 273, with no conversion in any setting.

**Marks** as ``kelvin_to_celsius``: the temperature (B1), exact, engine-graded.

**The draw.** A setting, uniformly (the user, 2026-12-21), then a whole number of
kelvin from its range; each range is the situation's real one:

- balloon (the source's): the air high up, 180 to 330 K;
- freezer: the air inside a kitchen freezer, 248 to 263 K (−25 to −10 °C; home
  freezers are run near −18 °C);
- oven: the air inside a cooking oven, 393 to 523 K (120 to 250 °C, an oven's
  dial);
- liquid nitrogen: 63 to 77 K, from its melting point to its boiling point
  (data tables: 63 K and 77 K);
- Mars: the ground at a lander on Mars, 150 to 290 K (lander and orbiter
  measurements run from about 120 K at the poles to about 293 K at noon on the
  equator, mostly 170 to 260 K).

Nothing is rejected.
"""

from __future__ import annotations

from content.problems.kelvin_to_celsius import BALLOON, gen_in, kelvin_to_celsius
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem

FREEZER = Setting("freezer", {"kelvin": Grid(248, 263)}, {"kelvin": "K"})
OVEN = Setting("oven", {"kelvin": Grid(393, 523)}, {"kelvin": "K"})
LIQUID_NITROGEN = Setting("liquid nitrogen", {"kelvin": Grid(63, 77)}, {"kelvin": "K"})
MARS = Setting("Mars", {"kelvin": Grid(150, 290)}, {"kelvin": "K"})
SETTINGS = (BALLOON, FREEZER, OVEN, LIQUID_NITROGEN, MARS)


celsius_from_kelvin = Problem(
    id="celsius_from_kelvin",
    type_id="celsius_from_kelvin",
    name="A temperature in kelvin, in degrees Celsius, in several settings",
    artifact_type="practice",
    problem_spec=gen_in(SETTINGS),
    verifier_spec=kelvin_to_celsius.verifier_spec,
    corpus_anchor=kelvin_to_celsius.corpus_anchor,
)
