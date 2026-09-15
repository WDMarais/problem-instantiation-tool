"""
A step-rule context calculation — ``started_block_charge``.

A parking garage is free for its first ``free`` minutes, then charges R``rate`` for
every block of ``block`` minutes *or part thereof*. For a stay of ``minutes`` the
charge is

    rate · ⌈(minutes − free) / block⌉

The mark is reading "or part thereof" as rounding the block count **up**, so the
stay never ends on a block boundary, where rounding up and rounding down agree and
the rule goes untested: the time past the free period is ``whole`` blocks plus
1 … block−1 minutes, and the charge is rate · (whole + 1). The two classic slips
land elsewhere — rounding down gives rate · whole, and forgetting the free period
charges for it too.

One numeric answer (the charge in rand), an exact integer, 2 marks.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_FREE_MINUTES = [30, 45, 60, 90, 120]
_BLOCK_MINUTES = [10, 15, 20, 30]
_RATES = [4, 5, 6, 8, 10, 12, 15]  # rand per block


def _gen(rng: random.Random) -> dict:
    free = rng.choice(_FREE_MINUTES)
    block = rng.choice(_BLOCK_MINUTES)
    rate = rng.choice(_RATES)
    whole = rng.randint(1, 8)  # whole blocks past the free period
    extra = rng.randint(1, block - 1)  # minutes into the next block, never 0
    started = whole + 1
    return {
        "free": free,
        "block": block,
        "rate": rate,
        "minutes": free + whole * block + extra,
        "whole": whole,
        "extra": extra,
        "started": started,
        "charge": rate * started,
    }


started_block_charge = Problem(
    id="started_block_charge",
    type_id="started_block_charge",
    name="Charge per started block after a free period (a step rule)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={
        "kind": "numeric_equality",
        "marks_possible": 2,
        "param_key": "charge",
        "tolerance": 0.01,
    },
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="2.6", marks=2),
)
