"""Every served paper's memo ticks add up to its marks (worksheets.ticks).

Every marked slot's memo marks its lines with ``MemoLine``, on every seed the
suite covers: the engine ticks add up to the marks the engine grades, the hand
ticks to the rest, so every served slot shows where its marks are earned."""

from __future__ import annotations

from functools import lru_cache

import pytest

from worksheets.paper import PAPERS, build_paper
from worksheets.ticks import TickMismatch, check_slot, is_ticked

SEEDS = (1, 2, 3)


@lru_cache(maxsize=None)
def _rendered(paper: str, seed: int):
    return build_paper(PAPERS[paper], seed=seed)


def _marked_slots(paper: str, seed: int):
    return [rs for rs in _rendered(paper, seed) if not rs.is_stem]


@pytest.mark.parametrize("paper", list(PAPERS))
def test_every_marked_slot_is_ticked_and_adds_up(paper):
    failures = []
    for seed in SEEDS:
        for rs in _marked_slots(paper, seed):
            where = f"{paper} seed {seed} {rs.slot.number}: "
            if not is_ticked(rs.memo_steps):
                failures.append(f"{where}no ticked line")
                continue
            try:
                check_slot(rs, where=where)
            except TickMismatch as e:
                failures.append(str(e))
    assert not failures, "\n".join(failures)
