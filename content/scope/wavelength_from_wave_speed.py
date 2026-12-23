"""In-scope predicate (F1) for ``content.problems.wavelength_from_wave_speed``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.wavelength_from_wave_speed import wavelength_from_wave_speed
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's frequency and wave speed, each (least, most, step) in the
# setting's own unit, written apart from the generator's grids
_RANGES = {
    "sound in air": {"f": (100, 2000, 1), "v": (330, 350, 1)},
    "ripple tank": {"f": (8, 20, 1), "v": (15, 35, 1)},
    "ultrasound": {"f": ("2", "12", "0.5"), "v": (1500, 1600, 10)},
    "echo-sounder": {"f": (10, 200, 1), "v": (1450, 1540, 10)},
    "FM radio": {"f": ("87.5", "108", "0.1"), "v": (3 * 10**8, 3 * 10**8, 1)},
}


def _on(x, least, most, step) -> bool:
    x = Fraction(str(x))
    least, most, step = Fraction(least), Fraction(most), Fraction(step)
    return least <= x <= most and ((x - least) / step).denominator == 1


@in_scope_of(wavelength_from_wave_speed)
def wavelength_from_wave_speed_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a setting, a frequency and a wave speed, each in the setting's
    unit. The tutee finds the wavelength in metres. In scope when the setting is
    one of the five and both givens are on its grid (sound in air: 100 to
    2000 Hz at 330 to 350 m/s; and so on) — checked independently of the
    generator."""
    p = instance.params
    if p["setting"] not in _RANGES:
        return [f"setting {p['setting']!r} is not one of {sorted(_RANGES)}"]
    return [
        f"{p['setting']}: {key} {p[key]}, not on {grid}"
        for key, grid in _RANGES[p["setting"]].items()
        if not _on(p[key], *grid)
    ]
