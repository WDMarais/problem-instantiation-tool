"""In-scope predicate (F1) for ``content.problems.force_from_momentum``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.force_from_momentum import force_from_momentum
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's mass, speed and time, each (least, most, step) in the setting's
# own unit, written apart from the generator's grids
_RANGES = {
    "landing": {
        "m": (40, 90, 1),
        "v": ("1", "9.9", "0.1"),
        "t": ("0.1", "0.99", "0.01"),
    },
    "cricket catch": {
        "m": (140, 165, 1),
        "v": (10, 35, 1),
        "t": ("0.05", "0.2", "0.01"),
    },
    "crash test": {
        "m": (800, 2000, 10),
        "v": ("8", "16", "0.1"),
        "t": ("0.06", "0.12", "0.01"),
    },
    "ship berthing": {
        "m": (1000, 20_000, 100),
        "v": ("0.1", "0.3", "0.01"),
        "t": (5, 20, 1),
    },
    "hammer": {
        "m": ("0.3", "0.7", "0.05"),
        "v": ("3", "10", "0.1"),
        "t": ("1", "5", "0.1"),
    },
}


def _on(x, least, most, step) -> bool:
    x = Fraction(str(x))
    least, most, step = Fraction(least), Fraction(most), Fraction(step)
    return least <= x <= most and ((x - least) / step).denominator == 1


@in_scope_of(force_from_momentum)
def force_from_momentum_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a setting, a mass, a speed and the time to stop, each in the
    setting's unit. The tutee finds the resultant force. In scope when the
    setting is one of the five and every given is on its grid (landing: 40 to
    90 kg, 1.0 to 9.9 m/s, 0.10 to 0.99 s; and so on) — checked independently
    of the generator."""
    p = instance.params
    if p["setting"] not in _RANGES:
        return [f"setting {p['setting']!r} is not one of {sorted(_RANGES)}"]
    return [
        f"{p['setting']}: {key} {p[key]}, not on {grid}"
        for key, grid in _RANGES[p["setting"]].items()
        if not _on(p[key], *grid)
    ]
