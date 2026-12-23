"""
``hubble_law_speed`` (practice on Cambridge 0625 2026 May/June P42 11(c)(ii), 2
marks): a galaxy's distance, given in light-years, in metres or in megaparsecs;
asked, its speed away from the Earth.

``hubble_recession_speed`` over more settings than the source's: the same
generator, template and marks. The paper slot keeps ``hubble_recession_speed``
(the source's setting only). A galaxy is a galaxy, so the settings here are the
units the distance comes in, each with the H₀ that goes with it:

- light-years (the source's): H₀ = 2.2 × 10⁻¹⁸ per second and 1 light-year =
  9.5 × 10¹⁵ m, both printed; the distance to metres, then v = H₀d, in m/s;
- metres: the same H₀, no conversion; v = H₀d, in m/s;
- megaparsecs: H₀ = 70 km/s per Mpc, the unit astronomers quote it in (measured
  values are 67 to 74; 70 km/s per Mpc is 2.3 × 10⁻¹⁸ per second, near the
  syllabus's value); no conversion; v = H₀d, in km/s.

**Accuracy and marks** as ``hubble_recession_speed``: ``rounded_equality`` to 2 sf
by 0625's rule, one step of 2 marks (C1 and A2).

**The draw.** A setting, uniformly (the user, 2026-12-21), then a distance to
2 sf in its unit:

- light-years: 1.0 × 10⁶ to 9.9 × 10⁹, as the source's family;
- metres: 1.0 × 10²² to 9.9 × 10²⁵ m, the same span (10²² m is about a million
  light-years);
- megaparsecs: 10 to 990 Mpc, from about the Virgo cluster's distance (the
  Hubble flow is measured from about 20 Mpc out) to where v is still under a
  quarter of light's speed.

The ranges follow the Hubble Space Telescope Key Project's and later reviews'
figures. Nothing is rejected.
"""

from __future__ import annotations

from content.problems.hubble_recession_speed import (
    LIGHT_YEARS,
    distance_grids,
    gen_in,
    hubble_recession_speed,
)
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem

METRES = Setting("metres", *distance_grids("m", Grid(22, 25)))
MEGAPARSECS = Setting("megaparsecs", *distance_grids("Mpc", Grid(1, 2)))
SETTINGS = (LIGHT_YEARS, METRES, MEGAPARSECS)


hubble_law_speed = Problem(
    id="hubble_law_speed",
    type_id="hubble_law_speed",
    name="A galaxy's recession speed by Hubble's law, in several units",
    artifact_type="practice",
    problem_spec=gen_in(SETTINGS),
    verifier_spec=hubble_recession_speed.verifier_spec,
    corpus_anchor=hubble_recession_speed.corpus_anchor,
)
