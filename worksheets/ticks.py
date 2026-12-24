"""
Where a paper slot's marks are earned: the ticks on its memo lines.

A template marks the lines that earn something with ``MemoLine`` (engine ticks for
the answers a verifier step grades, hand ticks for the method lines the paper
pays for and no step covers). On a paper, a slot's ticks must add up to its marks,
split the same way: the engine ticks to ``auto_marks``, the hand ticks to the
rest. ``check_slot`` says so, loudly, and the suite runs it on every served paper.
"""

from __future__ import annotations

from dataclasses import dataclass

from worksheets.cards import MemoLine, line_ticks
from worksheets.items import Placeholder


class UnknownTickKey(LookupError):
    """A slot's ``hand_ticks`` names a key that none of its memo lines carries."""


class TickMismatch(ValueError):
    """A slot's memo ticks don't add up to its marks: the engine ticks to the marks
    the engine grades, or the hand ticks to the marks marked by hand."""


@dataclass(frozen=True)
class SlotTicks:
    engine: int
    hand: int

    @property
    def total(self) -> int:
        return self.engine + self.hand


def slot_ticks(memo_steps) -> SlotTicks:
    """The ticks on a slot's memo lines, summed."""
    engine = hand = 0
    for line in memo_steps:
        e, h = line_ticks(line)
        engine += e
        hand += h
    return SlotTicks(engine, hand)


def is_ticked(memo_steps) -> bool:
    """Whether any of the lines carries tick data (a ``MemoLine``), even zero."""
    return any(isinstance(line, MemoLine) for line in memo_steps)


def expected_ticks(rs) -> SlotTicks:
    """What a rendered slot's ticks must add up to: ``auto_marks`` engine ticks
    and the rest by hand. A static slot is all hand: nothing grades it."""
    auto = rs.auto_marks or 0
    return SlotTicks(auto, rs.slot.marks - auto)


def check_slot(rs, where: str = "") -> None:
    """Raise ``TickMismatch`` unless ``rs``'s memo ticks add up to its marks, split
    as ``expected_ticks`` says. A stem has no marks and no memo, and a placeholder
    has nothing to mark yet; both pass."""
    if rs.is_stem or isinstance(rs.response, Placeholder):
        return
    got, want = slot_ticks(rs.memo_steps), expected_ticks(rs)
    if got != want:
        raise TickMismatch(
            f"{where}{rs.slot.number} ({rs.slot.problem_id or 'static'}): memo ticks "
            f"engine {got.engine} + hand {got.hand}, but the slot is worth engine "
            f"{want.engine} + hand {want.hand}"
        )


def retick(memo_steps, hand_ticks, where: str = "") -> list:
    """``memo_steps`` with the hand ticks a paper sets on keyed lines: for each
    ``(key, n)`` in ``hand_ticks``, every line keyed ``key`` gets ``n`` hand
    ticks (its engine ticks kept). Raises ``UnknownTickKey`` for a key no line
    carries."""
    wanted = dict(hand_ticks)
    seen = set()
    out = []
    for line in memo_steps:
        key = getattr(line, "key", None)
        if key in wanted:
            seen.add(key)
            line = MemoLine(
                str(line),
                engine=line.engine,
                hand=wanted[key],
                key=key,
                at=line.at,
                prose=line.prose,
            )
        out.append(line)
    missing = sorted(set(wanted) - seen)
    if missing:
        raise UnknownTickKey(f"{where}hand_ticks names {missing}: no memo line has it")
    return out
