"""In-scope predicate (F1) for ``content.problems.charge_from_current``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.charge_from_current import charge_from_current
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's current and time, in its own units, as (least, most, step),
# written apart from the generator's grids; the lamp's current is checked as
# 2 significant figures instead
_RANGES = {
    "lamp": (None, (10, 600, 1)),
    "phone charging": (("0.5", "3.0", "0.1"), ("0.5", "4.0", "0.5")),
    "indicator LED": ((2, 30, 1), (10, 600, 1)),
    "lightning stroke": ((10_000, 50_000, 1000), ("0.02", "0.20", "0.01")),
    "fast charger": ((100, 350, 10), (10, 60, 1)),
}


def _on(x, least, most, step) -> bool:
    x = Fraction(str(x))
    least, most, step = Fraction(least), Fraction(most), Fraction(step)
    return least <= x <= most and ((x - least) / step).denominator == 1


def _two_figures_lamp(x) -> bool:
    i = Fraction(str(x))
    two = (i * 100).denominator == 1 if i < 1 else (i * 10).denominator == 1
    return Fraction(1, 10) <= i <= Fraction(99, 10) and two


@in_scope_of(charge_from_current)
def charge_from_current_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a setting, a current and a time in the setting's units. The
    tutee finds the charge. In scope when the setting is one of the five and
    both givens are on its grid (the lamp: 0.10 to 9.9 A to 2 sf for 10 to
    600 s, and so on) — checked independently of the generator."""
    p = instance.params
    if p["setting"] not in _RANGES:
        return [f"setting {p['setting']!r} is not one of {sorted(_RANGES)}"]
    current, time = _RANGES[p["setting"]]
    reasons = []
    ok = (
        _two_figures_lamp(p["current"])
        if current is None
        else _on(p["current"], *current)
    )
    if not ok:
        reasons.append(f"{p['setting']}: current {p['current']}, off its grid")
    if not _on(p["t"], *time):
        reasons.append(f"{p['setting']}: time {p['t']}, not on {time}")
    return reasons
