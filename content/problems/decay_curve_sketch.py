"""
``decay_curve_sketch`` (practice on Cambridge 0625 2026 May/June P42 9(a)(ii), 3
marks): an amount of a radioactive isotope is sealed somewhere that takes in no
more of it; the student sketches how it falls, and labels one point.

``decay_curve_draw`` over more isotopes than the source's: the same generator,
template, points and marks, the half-life and the units going with the setting. The
paper slot keeps ``decay_curve_draw`` (carbon-14 in a tree only).

**The draw.** A setting, uniformly, then each given from its grid. Every amount
halves twice exactly to one decimal place at most, and every time axis runs from
about 2.3 to 3.5 half-lives, past the second with room for its label. Half-lives
are the accepted values rounded; amounts are the situation's real size:

- tree (the source's): carbon-14, 5700 years;
- volcanic ash: potassium-40, 1250 million years; 8 to 60 µg, what some grams to
  tens of grams of ash hold (potassium is a few per cent of it, 0.012% of that
  potassium-40);
- basement air: radon-222, 3.8 days; 8 to 60 million atoms, about 20 to 130
  decays a second, a cubic metre of ordinary to high-radon air;
- meteorite: uranium-238, 4.5 billion years; 8 to 60 µg, a stone of some
  kilograms at about 0.01 parts per million;
- supernova: cobalt-56, 77 days; 8 to 60 thousand Earth masses, 0.02 to 0.2 of the
  Sun's. Cobalt-56 is itself made by a faster decay, so the card says that is over;
- space probe: plutonium-238, 88 years; 4 to 32 kg, one to three generators;
- hospital: iodine-131, 8 days; 8 to 60 ng, tens to hundreds of megabecquerels;
- smoke detector: americium-241, 430 years; 200 to 400 ng (typically 290).

Crude oil and a dinosaur's own bones are left out on purpose: both are far too old
to have any carbon-14 left to draw.
"""

from __future__ import annotations

import sympy

from content.problems.decay_curve_draw import TREE, Decay, decay_curve_draw, gen_in
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem


def _decay(name, half_life, amount, unit, span, time, axis="mass") -> Decay:
    return Decay(
        Setting(name, {"amount": amount, "span": span}, {"amount": unit, "span": time}),
        half_life=half_life,
        axis=axis,
    )


_EVEN = Grid(8, 60, 2)

DECAYS = (
    TREE,
    _decay("volcanic ash", 1250, _EVEN, "µg", Grid(2900, 4300, 100), "million years"),
    _decay(
        "basement air",
        sympy.Rational(19, 5),
        _EVEN,
        "million atoms",
        Grid(9, 13),
        "days",
        axis="atoms",
    ),
    _decay(
        "meteorite",
        sympy.Rational(9, 2),
        _EVEN,
        "µg",
        Grid(11, 15),
        "billion years",
    ),
    _decay(
        "supernova",
        77,
        _EVEN,
        "thousand Earth masses",
        Grid(180, 270, 10),
        "days",
    ),
    _decay("space probe", 88, Grid(4, 32, 2), "kg", Grid(210, 300, 10), "years"),
    _decay("hospital", 8, _EVEN, "ng", Grid(19, 28), "days"),
    _decay(
        "smoke detector", 430, Grid(200, 400, 10), "ng", Grid(1000, 1500, 100), "years"
    ),
)


decay_curve_sketch = Problem(
    id="decay_curve_sketch",
    type_id="decay_curve_sketch",
    name="Sketch the decay curve of a radioactive isotope, in several settings",
    artifact_type="practice",
    problem_spec=gen_in(DECAYS),
    verifier_spec=decay_curve_draw.verifier_spec,
    corpus_anchor=decay_curve_draw.corpus_anchor,
)
