"""
"Do the next line(s)": a placement item cut from a problem model's method.

One ask of a drawn problem, with its moves split in three: the moves before ``k`` are
shown with their results, moves ``k`` to ``m`` (inclusive, counted from 0) are asked,
and the moves after ``m`` are left out. Earlier asks are shown whole, later asks left
out. The student types the asked moves' results.

Grading is ``model.check`` as it is, with the shown results submitted as the model's
own values: an asked result that is right from the student's own earlier asked value
earns follow-through, the same as on the step-by-step page. Only the asked results'
verdicts are returned. A left-out move can't give an asked value away, since it comes
after; showing later moves in terms of named results ("x₁ = ?, x₂ = ?", then
"a₁ = 2x₁") is a later step.

Placement test, step 2 (board: placement-test.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.model import (
    Move,
    Op,
    ProblemModel,
    Verdict,
    check,
    givens_of,
)


class NextLinesError(ProblemEngineError):
    """An item can't be cut as asked: no such ask, ``k``..``m`` not a run of its
    moves, or a typed answer for a result the item doesn't ask for."""


@dataclass(frozen=True)
class NextLines:
    """One item: the model, the ask it is cut from, and the split of that ask's
    moves. ``shown`` are the results printed before the gap (earlier asks' and this
    ask's first ``k`` moves'), ``asked`` the moves whose results the student types,
    in order."""

    model: ProblemModel
    ask: str
    k: int
    m: int
    givens: dict[str, Any]
    shown: dict[str, Any]
    shown_moves: tuple[Move, ...]
    asked: tuple[Move, ...]

    def asked_names(self) -> tuple[str, ...]:
        """The results the student types, in the method's order."""
        return tuple(n for mv in self.asked for n in mv.results)

    def expected(self) -> dict[str, Any]:
        """The model's value for each asked result."""
        return {n: v for mv in self.asked for n, v in mv.results.items()}


def next_lines(
    model: ProblemModel, ask: str, k: int, m: int | None = None
) -> NextLines:
    """The item asking for moves ``k``..``m`` of ``ask`` (just move ``k`` when ``m``
    is left out)."""
    m = k if m is None else m
    keys = [a.key for a in model.asks]
    if ask not in keys:
        raise NextLinesError(f"{model.problem_id}: no ask {ask!r} (asks: {keys})")
    i = keys.index(ask)
    moves = model.asks[i].moves
    if not 0 <= k <= m < len(moves):
        raise NextLinesError(
            f"{model.problem_id}/{ask}: moves {k}..{m} are not a run of its "
            f"{len(moves)} moves"
        )
    before = [mv for a in model.asks[:i] for mv in a.moves] + list(moves[:k])
    shown = {n: v for mv in before for n, v in mv.results.items()}
    return NextLines(
        model=model,
        ask=ask,
        k=k,
        m=m,
        givens=givens_of(model),
        shown=shown,
        shown_moves=tuple(moves[:k]),
        asked=tuple(moves[k : m + 1]),
    )


def grade(item: NextLines, ops: dict[str, Op], typed: dict[str, Any]) -> list[Verdict]:
    """A verdict for each asked result, in order. ``typed`` holds the student's
    values by result name (already parsed); a result left out of it is
    ``"missing"``."""
    asked = item.asked_names()
    extra = set(typed) - set(asked)
    if extra:
        raise NextLinesError(
            f"{item.model.problem_id}/{item.ask}: typed values for {sorted(extra)}, "
            f"which this item doesn't ask for (it asks {list(asked)})"
        )
    asked_set = set(asked)
    return [
        v
        for v in check(item.model, ops, {**item.shown, **typed})
        if v.ask == item.ask and v.name in asked_set
    ]
