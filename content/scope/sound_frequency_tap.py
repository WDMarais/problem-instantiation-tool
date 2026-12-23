"""In-scope predicate (F1) for ``content.problems.sound_frequency_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.sound_frequency_tap import SENTENCES, sound_frequency_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# the frequencies, written again here: hearing runs 20 Hz to 20 kHz, and
# ultrasound is above the top of it
_BOTTOM, _TOP = 20.0, 20_000.0
_WANT = {"ultrasound": _TOP, "top": _TOP, "bottom": _BOTTOM}


def _hz(option: str) -> float:
    n, unit = option.split(" ")
    return float(n) * {"Hz": 1, "kHz": 1000}[unit]


@in_scope_of(sound_frequency_tap)
def sound_frequency_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a sentence on hearing or ultrasound with one gap and six
    frequencies in rising order. The tutee picks the frequency. In scope when the
    sentence is a known one, the six frequencies are distinct and rising, and
    only the one the sentence needs is accepted."""
    key = instance.params.get("sentence")
    if key not in SENTENCES:
        return [f"no such sentence: {key!r}"]
    blanks = instance.params.get("blanks") or []
    if len(blanks) != 1:
        return [f"one gap, got {len(blanks)}"]
    blank = blanks[0]
    problems = []
    hz = [_hz(o) for o in blank["options"]]
    if len(hz) != 6 or hz != sorted(set(hz)):
        problems.append(f"six frequencies, rising, got {blank['options']}")
    if blank.get("multi"):
        problems.append("the gap takes one frequency")
    if [_hz(a) for a in blank["accepted"]] != [_WANT[key]]:
        problems.append(f"accepts {blank['accepted']}, wants {_WANT[key]:g} Hz")
    return problems
