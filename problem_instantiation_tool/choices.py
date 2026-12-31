"""Marking for items answered by tapping: blanks, each a closed set of options.

A *blank* is one place a student picks: a word for a gap ("a vector has magnitude
and …"), a statement's time in a match, or every vector in a list ("underline each
vector quantity"). Each blank names the options it offers and the ones it accepts:
one blank may accept several (any one source of background radiation), and a
``multi`` blank takes several picks, each right or wrong on its own.

The count is the right picks less the wrong ones on a ``multi`` blank (an extra
wrong pick cancels a right one, the list rule of the Cambridge mark schemes). A
step's marks follow from the count: one mark per right pick by default, or by
``thresholds``, the counts that earn each mark in turn ("B2, or B1 for 2 correct":
``(2, 3)`` on a list of three), or by ``groups``, the blanks each mark needs all
right together (one mark for both a quantity and how it changes: ``((0, 1), (2,))``).

Pure data: nothing here renders a blank or parses a tap. The paper page and the
API mark with the same rule (the page's copy of it is tested against this one).
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass

from .exceptions import ProblemEngineError


class ChoiceSpecError(ProblemEngineError):
    """A choices step or its blanks are malformed: a blank that accepts an option
    it does not offer, offers none, or thresholds that are not one ascending count
    per mark. An authoring bug in the content, raised when the step is built."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ChoiceAttemptError(ProblemEngineError):
    """A student's picks don't fit the blanks: the wrong number of blanks, several
    picks on a single blank, or a pick that is not one of the blank's options."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Blank:
    """One place to pick: the options shown (in order) and those accepted."""

    options: tuple[str, ...]
    accepted: frozenset[str]
    multi: bool = False

    def __repr__(self) -> str:
        """The dataclass's own, with ``accepted`` in the order of ``options``: a
        frozenset's own order changes with the process's hash seed, and the pins
        hash this (``worksheets.pin_outputs``). One accepted option reads as before."""
        accepted = ", ".join(repr(o) for o in self.options if o in self.accepted)
        return (
            f"Blank(options={self.options!r}, accepted=frozenset({{{accepted}}}), "
            f"multi={self.multi!r})"
        )

    def __post_init__(self) -> None:
        if not self.options:
            raise ChoiceSpecError("a blank offers no options")
        if len(set(self.options)) != len(self.options):
            raise ChoiceSpecError(f"a blank offers an option twice: {self.options}")
        if not self.accepted:
            raise ChoiceSpecError(f"a blank accepts none of {self.options}")
        stray = self.accepted - set(self.options)
        if stray:
            raise ChoiceSpecError(
                f"a blank accepts {sorted(stray)}, which it does not offer "
                f"({self.options})"
            )

    @classmethod
    def of(cls, raw: dict) -> Blank:
        """A blank from its params form: ``{"options", "accepted", "multi"}``."""
        try:
            return cls(
                options=tuple(raw["options"]),
                accepted=frozenset(raw["accepted"]),
                multi=bool(raw.get("multi", False)),
            )
        except (KeyError, TypeError) as exc:
            raise ChoiceSpecError(f"a blank's params {raw!r} lack {exc}") from exc


def blanks_of(raw: Sequence[dict]) -> tuple[Blank, ...]:
    """The blanks a generator put in its params (``params["blanks"]``)."""
    if not raw:
        raise ChoiceSpecError("a choices step has no blanks")
    return tuple(Blank.of(b) for b in raw)


def check_thresholds(thresholds: Sequence[int] | None, marks: int) -> None:
    """Thresholds name the count each mark needs, one per mark, rising."""
    if thresholds is None:
        return
    t = list(thresholds)
    if len(t) != marks or any(n < 1 for n in t) or t != sorted(set(t)):
        raise ChoiceSpecError(
            f"thresholds {t} must be {marks} rising counts of at least 1, one per mark"
        )


def check_groups(
    groups: Sequence[Sequence[int]] | None, blanks: Sequence[Blank], marks: int
) -> None:
    """Groups split the blanks (by position), one group per mark, each blank in one
    group and none of them ``multi``."""
    if groups is None:
        return
    placed = sorted(i for g in groups for i in g)
    if (
        len(groups) != marks
        or placed != list(range(len(blanks)))
        or not all(groups)
        or any(b.multi for b in blanks)
    ):
        raise ChoiceSpecError(
            f"groups {[list(g) for g in groups]} must be {marks}, one per mark, and "
            f"place each of the {len(blanks)} single-pick blanks once"
        )


def _picks(blank: Blank, pick: object) -> frozenset[str]:
    """One blank's picks as a set: none, one, or (on a multi blank) several."""
    if pick is None:
        return frozenset()
    if isinstance(pick, str):
        got = frozenset({pick})
    elif isinstance(pick, Collection):
        got = frozenset(pick)
        if not all(isinstance(p, str) for p in got):
            raise ChoiceAttemptError(f"picks must be option strings, got {pick!r}")
    else:
        raise ChoiceAttemptError(f"a pick must be an option string, got {pick!r}")
    if len(got) > 1 and not blank.multi:
        raise ChoiceAttemptError(f"one pick on this blank, got {sorted(got)}")
    stray = got - set(blank.options)
    if stray:
        raise ChoiceAttemptError(f"{sorted(stray)} are not options of this blank")
    return got


def count_right(blanks: Sequence[Blank], picks: Sequence[object]) -> int:
    """Right picks less wrong ones on multi blanks, never below 0. A wrong pick on
    a single blank only misses its own mark."""
    if len(picks) != len(blanks):
        raise ChoiceAttemptError(f"{len(blanks)} blanks, got {len(picks)} answers")
    count = 0
    for blank, pick in zip(blanks, picks):
        got = _picks(blank, pick)
        right = len(got & blank.accepted)
        if blank.multi:
            count += right - len(got - blank.accepted)
        else:
            count += right
    return max(0, count)


def groups_right(
    blanks: Sequence[Blank], picks: Sequence[object], groups: Sequence[Sequence[int]]
) -> int:
    """How many groups have every blank right: the marks a grouped step earns."""
    count_right(blanks, picks)  # refuses picks that don't fit the blanks
    return sum(
        count_right([blanks[i] for i in g], [picks[i] for i in g]) == len(g)
        for g in groups
    )


def marks_for(count: int, marks: int, thresholds: Sequence[int] | None) -> int:
    """The marks a count earns: one per right pick up to ``marks``, or by
    ``thresholds`` (the count each mark needs)."""
    if thresholds is None:
        return min(count, marks)
    return sum(1 for t in thresholds if count >= t)


def full_count(blanks: Sequence[Blank]) -> int:
    """The count of a fully right answer: one per single blank, every accepted
    option on a multi blank."""
    return sum(len(b.accepted) if b.multi else 1 for b in blanks)
