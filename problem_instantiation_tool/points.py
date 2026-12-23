"""Marking for explain items: the student ticks the memo's points they made.

pit can't read a written explanation, so the student compares their answer with the
memo's points and ticks the ones they made; the marks follow from the ticks by the
memo's rule. The points come in *groups*, each with a *cap*: "any two of these
four" is one group of four with cap 2; two points marked separately are two groups
of one, cap 1 each. A point may *need* another: it counts only when that point is
ticked too (a ray "parallel to the axis" earns nothing unless it then converges).

Marks are the sum over groups of min(cap, points counted in the group), never past
the step's marks. Points are numbered across all groups in order; an attempt is the
list of ticked numbers.

Pure data: nothing here renders a point. The paper page and the API mark with the
same rule (the page's copy of it is tested against this one).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .exceptions import ProblemEngineError


class PointsSpecError(ProblemEngineError):
    """A points step is malformed: an empty group or point, a cap outside 1 to the
    group's size, caps that can't reach the step's marks, or a point that needs a
    point that isn't there (or needs itself, or round in a loop). An authoring bug
    in the content, raised when the step is built."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class PointsAttemptError(ProblemEngineError):
    """A student's ticks don't fit the points: not a list of point numbers, a
    number out of range, or the same point ticked twice."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Point:
    """One point the memo looks for, in our words, and the point it needs."""

    text: str
    needs: int | None = None


@dataclass(frozen=True)
class PointGroup:
    """Points of which up to ``cap`` count."""

    points: tuple[Point, ...]
    cap: int


def _point(raw: object) -> Point:
    if isinstance(raw, str):
        text, needs = raw, None
    elif isinstance(raw, dict) and "text" in raw:
        text, needs = raw["text"], raw.get("needs")
    else:
        raise PointsSpecError(f"a point is a string or {{'text', 'needs'}}: {raw!r}")
    if not isinstance(text, str) or not text.strip():
        raise PointsSpecError(f"a point has no text: {raw!r}")
    if needs is not None and (not isinstance(needs, int) or isinstance(needs, bool)):
        raise PointsSpecError(f"a point needs a point number, got {needs!r}")
    return Point(text, needs)


def groups_of(raw: Sequence[dict]) -> tuple[PointGroup, ...]:
    """The groups a generator put in its params (``params["points"]``): each
    ``{"points": [text or {"text", "needs"}, ...], "cap": n}``."""
    if not raw:
        raise PointsSpecError("a points step has no groups")
    groups = []
    for g in raw:
        try:
            points = tuple(_point(p) for p in g["points"])
            cap = g["cap"]
        except (KeyError, TypeError) as exc:
            raise PointsSpecError(f"a group's params {g!r} lack {exc}") from exc
        if not points:
            raise PointsSpecError("a group has no points")
        if not isinstance(cap, int) or not 1 <= cap <= len(points):
            raise PointsSpecError(
                f"a group of {len(points)} points has cap {cap!r}; "
                f"it must be 1 to {len(points)}"
            )
        groups.append(PointGroup(points, cap))
    flat = [p for g in groups for p in g.points]
    for i, p in enumerate(flat):
        if p.needs is None:
            continue
        if p.needs == i:
            raise PointsSpecError(f"point {i} needs itself")
        if not 0 <= p.needs < len(flat):
            raise PointsSpecError(f"point {i} needs point {p.needs}, which isn't there")
        seen, j = {i}, p.needs
        while j is not None:
            if j in seen:
                raise PointsSpecError(f"point {i}'s needs go round in a loop")
            seen.add(j)
            j = flat[j].needs
    return tuple(groups)


def check_marks(groups: Sequence[PointGroup], marks: int) -> None:
    """The caps must be able to reach the step's marks."""
    reach = sum(g.cap for g in groups)
    if reach < marks:
        raise PointsSpecError(f"the caps add up to {reach}, short of {marks} marks")


def _ticked(groups: Sequence[PointGroup], ticks: object) -> frozenset[int]:
    size = sum(len(g.points) for g in groups)
    if not isinstance(ticks, (list, tuple)):
        raise PointsAttemptError(f"ticks are a list of point numbers, got {ticks!r}")
    if not all(isinstance(t, int) and not isinstance(t, bool) for t in ticks):
        raise PointsAttemptError(f"ticks are point numbers, got {ticks!r}")
    if len(set(ticks)) != len(ticks):
        raise PointsAttemptError(f"a point ticked twice: {ticks!r}")
    stray = [t for t in ticks if not 0 <= t < size]
    if stray:
        raise PointsAttemptError(f"no points numbered {stray} (there are {size})")
    return frozenset(ticks)


def marks_for(groups: Sequence[PointGroup], ticks: object, marks: int) -> int:
    """The marks the ticked points earn: per group up to its cap, a point counting
    only with the point it needs (and that one's needs), never past ``marks``."""
    ticked = _ticked(groups, ticks)
    flat = [p for g in groups for p in g.points]

    def counts(i: int) -> bool:
        return i in ticked and (flat[i].needs is None or counts(flat[i].needs))

    total, start = 0, 0
    for g in groups:
        n = sum(1 for i in range(start, start + len(g.points)) if counts(i))
        total += min(g.cap, n)
        start += len(g.points)
    return min(total, marks)
