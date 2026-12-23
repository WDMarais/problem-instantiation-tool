"""In-scope predicate (F1) for ``content.problems.speed_time_motion_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.speed_time_motion_tap import speed_time_motion_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# what each section shows, written again here: the sign of the change of speed
# says accelerating or decelerating, and a steepening slope is a growing rate
_NAMES = {
    (1, "straight"): "constant acceleration",
    (1, "steepening"): "increasing acceleration",
    (1, "flattening"): "decreasing acceleration",
    (-1, "straight"): "constant deceleration",
    (-1, "steepening"): "increasing deceleration",
    (-1, "flattening"): "decreasing deceleration",
}
_ALL = {*_NAMES.values(), "at rest", "constant speed"}


def _shows(seg: dict) -> str:
    dv = seg["v1"] - seg["v0"]
    if dv == 0:
        return "constant speed" if seg["v0"] > 0 else "at rest"
    return _NAMES[(1 if dv > 0 else -1, seg["shape"])]


def _journey_problems(segments: list[dict]) -> list[str]:
    if len(segments) != 4:
        return [f"four sections, got {len(segments)}"]
    problems = []
    if segments[0]["t0"] != 0 or segments[0]["v0"] != 0:
        problems.append("the journey starts at rest at time 0")
    for n, seg in enumerate(segments):
        if seg["t1"] <= seg["t0"]:
            problems.append(f"section {n} runs backwards in time")
        if min(seg["v0"], seg["v1"]) < 0:
            problems.append(f"section {n} has a negative speed")
        if seg["shape"] not in ("straight", "steepening", "flattening"):
            problems.append(f"section {n} has no such shape: {seg['shape']!r}")
        if seg["v0"] == seg["v1"] and seg["shape"] != "straight":
            problems.append(f"section {n} is flat but drawn bent")
        if n and (seg["t0"], seg["v0"]) != (
            segments[n - 1]["t1"],
            segments[n - 1]["v1"],
        ):
            problems.append(f"section {n} doesn't start where section {n - 1} ends")
        if n and _shows(seg) == _shows(segments[n - 1]):
            problems.append(
                f"sections {n - 1} and {n} show the same motion, so the point"
                " between them marks no change"
            )
    return problems


@in_scope_of(speed_time_motion_tap)
def speed_time_motion_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a speed-time graph of four joined sections from rest, and
    three of them to describe, four motions offered each. In scope when the
    journey is continuous from rest, three distinct sections are asked in order,
    and each row offers four distinct motions and accepts only the one its
    section shows."""
    p = instance.params
    problems = _journey_problems(p.get("segments") or [])
    if problems:
        return problems
    asked = p.get("asked") or []
    if len(asked) != 3 or asked != sorted(set(asked)) or not set(asked) <= {0, 1, 2, 3}:
        return [f"three sections asked, in order, got {asked}"]
    blanks = p.get("blanks") or []
    if len(blanks) != 3:
        return [f"three rows, got {len(blanks)}"]
    for i, blank in zip(asked, blanks):
        want = _shows(p["segments"][i])
        options = blank["options"]
        if len(options) != 4 or len(set(options)) != 4 or not set(options) <= _ALL:
            problems.append(f"section {i} offers {options}")
        if want not in options:
            problems.append(f"section {i} doesn't offer {want!r}")
        if blank.get("multi"):
            problems.append(f"section {i} takes one motion")
        if list(blank["accepted"]) != [want]:
            problems.append(f"section {i} accepts {blank['accepted']}, shows {want!r}")
    return problems
