"""
``digit_cards_in_interval`` (Cambridge 0580 2025 Specimen P1 5, 1 mark): four digit
cards, each to be used once, to make one number inside a given interval.

The method: the interval fixes the first digit; put the other three in order until
the number falls inside.

**Marks**: B1, engine-graded as a ``one_of`` step: any number that fits is a full
answer.

**The draw.** Four different digits, 0 included (the source: 0, 1, 3, 5). The interval
lies within one thousand, as the source's does, so the first digit is settled and six
numbers are left. It holds two, three or four neighbours of those six (the source:
three), so several answers are right but not every order is. Its ends are multiples
of 10 (the source: 3020 and 3200), never a number the cards make, so "between" can't
be read two ways.
"""

from __future__ import annotations

import itertools
import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

COUNTS = (2, 3, 4)


def _tens_between(low: int, high: int) -> list[int]:
    """The multiples of 10 strictly between two numbers."""
    return list(range(low // 10 * 10 + 10, high, 10))


def _intervals(lead: int, rest: list[int]) -> list[tuple[list[int], list[int], tuple]]:
    """Each run of neighbouring numbers an interval can hold: the multiples of 10 it
    can start at, those it can end at, and the run."""
    made = sorted(
        1000 * lead + 100 * a + 10 * b + c for a, b, c in itertools.permutations(rest)
    )
    # the thousand itself, and the next, can be ends too
    walls = [1000 * lead - 1, *made, 1000 * lead + 1001]
    out = []
    for count in COUNTS:
        for i in range(1, len(made) - count + 2):
            lows = _tens_between(walls[i - 1], walls[i])
            highs = _tens_between(walls[i + count - 1], walls[i + count])
            if lows and highs:
                out.append((lows, highs, tuple(walls[i : i + count])))
    return out


def _gen(rng: random.Random) -> dict:
    lead = rng.randint(1, 9)
    rest = rng.sample([d for d in range(10) if d != lead], 3)
    lows, highs, answers = rng.choice(_intervals(lead, rest))
    cards = [lead, *rest]
    rng.shuffle(cards)
    return {
        "cards": tuple(cards),
        "low": rng.choice(lows),
        "high": rng.choice(highs),
        "answers": answers,
    }


digit_cards_in_interval = Problem(
    id="digit_cards_in_interval",
    type_id="digit_cards_in_interval",
    name="A number in an interval, from four digit cards",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "one_of", "marks_possible": 1, "param_key": "answers"},
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="5", marks=1
    ),
)
