"""In-scope predicate (F1) for ``content.problems.wave_wavelength``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.wave_wavelength import wave_wavelength
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(wave_wavelength)
def wave_wavelength_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a sound's frequency and the speed of sound in air. The tutee
    finds the wavelength. In scope when the frequency is 100 to 2000 Hz and the
    speed 330 to 350 m/s, whole numbers — checked independently of the
    generator."""
    p = instance.params
    reasons = []
    if not isinstance(p["f"], int) or not 100 <= p["f"] <= 2000:
        reasons.append(f"frequency {p['f']!r} Hz, not 100 to 2000")
    if not isinstance(p["v"], int) or not 330 <= p["v"] <= 350:
        reasons.append(f"speed {p['v']!r} m/s, not 330 to 350")
    return reasons
