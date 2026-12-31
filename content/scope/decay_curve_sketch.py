"""In-scope predicate (F1) for ``content.problems.decay_curve_sketch``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.decay_curve_sketch import decay_curve_sketch
from content.scope import in_scope_of
from content.scope.decay_curve_draw import curve_reasons
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's half-life, then its amount and its time span as (least, most,
# step), written apart from the generator's table
_RANGES = {
    "tree": ("5700", (8, 60, 2), (13_000, 20_000, 1000)),
    "volcanic ash": ("1250", (8, 60, 2), (2900, 4300, 100)),
    "basement air": ("3.8", (8, 60, 2), (9, 13, 1)),
    "meteorite": ("4.5", (8, 60, 2), (11, 15, 1)),
    "supernova": ("77", (8, 60, 2), (180, 270, 10)),
    "space probe": ("88", (4, 32, 2), (210, 300, 10)),
    "hospital": ("8", (8, 60, 2), (19, 28, 1)),
    "smoke detector": ("430", (200, 400, 10), (1000, 1500, 100)),
}


@in_scope_of(decay_curve_sketch)
def decay_curve_sketch_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an amount of an isotope, its half-life and the end of the time
    axis. In scope when the curve is well posed (``curve_reasons``), the setting is
    one of the eight, the half-life is its isotope's, and both draws are on its
    grid."""
    p = instance.params
    if p.get("setting") not in _RANGES:
        return [f"setting {p.get('setting')!r} is not one of {sorted(_RANGES)}"]
    half_life, amount, span = _RANGES[p["setting"]]
    problems = curve_reasons(instance)
    if Fraction(str(p["half_life"])) != Fraction(half_life):
        problems.append(f"{p['setting']}: half-life {p['half_life']}, not {half_life}")
    for key, (least, most, step) in (("amount", amount), ("span", span)):
        if p[key] not in range(least, most + 1, step):
            problems.append(f"{p['setting']}: {key} {p[key]} is off its range")
    return problems
