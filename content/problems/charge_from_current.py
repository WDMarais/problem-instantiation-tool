"""
``charge_from_current`` (practice on Cambridge 0625 2026 May/June P42 8(b)(iii), 2
marks): a current flows for a time, each given in the setting's own unit (A or mA;
s, ms, minutes or hours); asked, the charge that flows, in coulombs.

``charge_current_time`` over more settings than the source's: the same generator,
template and marks, the givens' magnitudes and units going with the setting. The
paper slot keeps ``charge_current_time`` (the source's setting only).

The method: the one given not in A or s converted (mA × 10⁻³, ms × 10⁻³, minutes
× 60 or hours × 3600; none in the source's setting), then Q = It. No setting needs
two conversions.

**Accuracy and marks** as ``charge_current_time``: ``rounded_equality`` to 2 sf by
0625's rule, one step of 2 marks (C1 and A2).

**The draw.** A setting, uniformly (the user, 2026-12-21), then each given from
its grid. The ranges are the situations' real ones, checked against LED
datasheets, USB charging ratings, lightning measurements (weather-service and
review figures) and fast chargers' ratings:

- lamp (the source's): 0.10 to 9.9 A to 2 sf for 10 to 600 s;
- phone charging: 0.50 to 3.0 A (steps of 0.1; a USB charger's 0.5 A to USB-C's
  3 A) for 0.5 to 4.0 hours (steps of 0.5);
- indicator LED: 2 to 30 mA (an indicator's 20 mA, give or take) for 10 to 600 s;
- lightning stroke: an average 1.0 × 10⁴ to 5.0 × 10⁴ A (steps of 1000; the
  median peak is 20 to 30 kA) for 0.02 to 0.20 ms (steps of 0.01; a stroke decays
  to half in tens of microseconds), so the charge is the measured 1 to 5 C or so;
- fast charging an electric car: 100 to 350 A (steps of 10; a fast charger's
  connector is rated to 350 to 500 A) for 10 to 60 minutes.

The current and the time are drawn independently. Nothing is rejected.
"""

from __future__ import annotations

from content.problems.charge_current_time import LAMP, charge_current_time, gen_in
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem

PHONE = Setting(
    "phone charging",
    {"current": Grid("0.5", "3.0", "0.1"), "t": Grid("0.5", "4.0", "0.5")},
    {"current": "A", "t": "h"},
)
LED = Setting(
    "indicator LED",
    {"current": Grid(2, 30), "t": Grid(10, 600)},
    {"current": "mA", "t": "s"},
)
LIGHTNING = Setting(
    "lightning stroke",
    {"current": Grid(10_000, 50_000, 1000), "t": Grid("0.02", "0.20", "0.01")},
    {"current": "A", "t": "ms"},
)
FAST_CHARGER = Setting(
    "fast charger",
    {"current": Grid(100, 350, 10), "t": Grid(10, 60)},
    {"current": "A", "t": "min"},
)
SETTINGS = (LAMP, PHONE, LED, LIGHTNING, FAST_CHARGER)


charge_from_current = Problem(
    id="charge_from_current",
    type_id="charge_from_current",
    name="Charge from a current and a time, in several settings",
    artifact_type="practice",
    problem_spec=gen_in(SETTINGS),
    verifier_spec=charge_current_time.verifier_spec,
    corpus_anchor=charge_current_time.corpus_anchor,
)
