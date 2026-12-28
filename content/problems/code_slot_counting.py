"""
Codes counted slot by slot — ``code_slot_counting`` (2024 Nov P1 Q12, 8 marks).

Printed: a four-character code of the form letter, digit, letter, digit, from the
26 letters and the ten digits. The parts:

- **free** (12.1, 2): letters and digits may repeat: 26 · 10 · 26 · 10;
- **restricted** (12.2, 4): some letters are barred, the code may not start with
  certain other letters, nothing repeats, and the last digit must be of a kind
  (odd, even, prime, or more than k). The restricted slots are counted first:
  the first letter from the allowed letters less the barred starts, the last
  digit from the digits of its kind, then the second digit from the nine digits
  left and the second letter from the allowed letters less the one used;
- **relaxed** (12.3, 2): one rule of 12.2 is dropped (the barred letters come
  back, repeats are allowed, or the start rule goes) and the count rises by a
  percentage.

**The draw.** 2 to 8 barred letters and 1 to 3 barred starts, drawn from the
alphabet without overlap, so a barred start is always a letter that could
otherwise be used; the digit rule and which rule 12.3 drops are each any of
theirs. The source: six barred letters, two barred starts, an odd last digit,
the barred letters back (18 · 9 · 19 · 5 = 15 390 to 24 · 9 · 25 · 5 = 27 000,
75,44%).

Engine-graded: the three counts and the percentage. The slot-by-slot set-up of
12.1 and 12.2 is hand-marked.
"""

from __future__ import annotations

import random
import string
from typing import NamedTuple

from content.steps import codes
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LETTERS = tuple(string.ascii_uppercase)
BARRED = range(2, 9)
STARTS = range(1, 4)
RULES = ("odd", "even", "prime", "more_than")
MORE_THAN = range(2, 7)
DROPS = ("barred", "repeats", "start")

OPS = codes.OPS


class _Step(NamedTuple):
    """A move before its result is known: the op, its inputs, the result's name."""

    op: str
    inputs: dict
    name: str


def _relaxed_moves(drop: str) -> tuple[_Step, ...]:
    """The first letter, second digit and second letter once ``drop`` is lifted;
    the last digit's count stands."""
    if drop == "barred":
        return (
            _Step("without", {"pool": "n_letters", "removed": "starts"}, "r_first"),
            _Step("one_fewer", {"pool": "n_digits"}, "r_second"),
            _Step("one_fewer", {"pool": "n_letters"}, "r_third"),
        )
    if drop == "repeats":
        return (
            _Step("without", {"pool": "allowed", "removed": "starts"}, "r_first"),
            _Step("without", {"pool": "n_digits", "removed": ()}, "r_second"),
            _Step("without", {"pool": "allowed", "removed": ()}, "r_third"),
        )
    return (
        _Step("without", {"pool": "allowed", "removed": ()}, "r_first"),
        _Step("one_fewer", {"pool": "n_digits"}, "r_second"),
        _Step("one_fewer", {"pool": "allowed"}, "r_third"),
    )


def _named(steps, r) -> tuple[Move, ...]:
    """Each step as a move, its one result read from ``r`` by name."""
    return tuple(Move(s.op, s.inputs, {s.name: r[s.name]}) for s in steps)


def _asks(r, drop: str) -> tuple[Ask, ...]:
    """The three asks, each move's results read from ``r`` by name (``None``
    while the generator replays them)."""
    restricted = (
        _Step("without", {"pool": "n_letters", "removed": "barred"}, "allowed"),
        _Step("without", {"pool": "allowed", "removed": "starts"}, "first"),
        _Step("digits_that", {"rule": "rule", "k": "k"}, "last"),
        _Step("one_fewer", {"pool": "n_digits"}, "second"),
        _Step("one_fewer", {"pool": "allowed"}, "third"),
        _Step(
            "slot_count",
            {"options": ("first", "second", "third", "last")},
            "n_restricted",
        ),
    )
    relaxed = (
        *_relaxed_moves(drop),
        _Step(
            "slot_count",
            {"options": ("r_first", "r_second", "r_third", "last")},
            "n_relaxed",
        ),
        _Step("pct_increase", {"old": "n_restricted", "new": "n_relaxed"}, "pct"),
    )
    free = (
        _Step(
            "slot_count",
            {"options": ("n_letters", "n_digits", "n_letters", "n_digits")},
            "n_free",
        ),
    )
    return (
        Ask("free", _named(free, r), answers=("n_free",)),
        Ask("restricted", _named(restricted, r), answers=("n_restricted",)),
        Ask("relaxed", _named(relaxed, r), answers=("n_relaxed", "pct")),
    )


class _Blank(dict):
    def __missing__(self, key):
        return None


def _givens(p: dict) -> dict:
    return {
        "n_letters": len(LETTERS),
        "n_digits": len(codes.DIGITS),
        "barred": tuple(p["barred"]),
        "starts": tuple(p["starts"]),
        "rule": p["rule"],
        "k": p["k"],
    }


def model(params: dict) -> ProblemModel:
    """The printed rules as a problem model."""
    return ProblemModel(
        "code_slot_counting", _givens(params), _asks(params, params["drop"])
    )


def solve(drawn: dict) -> dict:
    """The drawn rules with every move's result."""
    blank = ProblemModel(
        "code_slot_counting", _givens(drawn), _asks(_Blank(), drawn["drop"])
    )
    return {**drawn, **replay(blank, OPS)}


def _gen(rng: random.Random) -> dict:
    out = rng.sample(LETTERS, rng.choice(BARRED) + 3)
    n_barred = len(out) - 3
    n_starts = rng.choice(STARTS)
    rule = rng.choice(RULES)
    return solve(
        {
            "barred": tuple(sorted(out[:n_barred])),
            "starts": tuple(sorted(out[n_barred : n_barred + n_starts])),
            "rule": rule,
            "k": rng.choice(MORE_THAN) if rule == "more_than" else 0,
            "drop": rng.choice(DROPS),
        }
    )


def source_params() -> dict:
    """The source's rules (2024 Nov P1 Q12): D, F, I, Q, U, V barred; no start
    with W or Z; an odd last digit; 12.3 lets the barred letters back."""
    return solve(
        {
            "barred": tuple("DFIQUV"),
            "starts": ("W", "Z"),
            "rule": "odd",
            "k": 0,
            "drop": "barred",
        }
    )


# one draw per run of moves the model can have (content.model_catalogue.Family)
SCENARIOS = {
    f"{drop} dropped": solve({**source_params(), "drop": drop}) for drop in DROPS
}


def _step(key: str, part: str) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
    }


code_slot_counting = Problem(
    id="code_slot_counting",
    type_id="code_slot_counting",
    name="Codes counted slot by slot: free, restricted, one rule dropped",
    artifact_type="practice",
    problem_spec=_gen,
    # four answer marks of the 8; the slot-by-slot set-up by hand
    verifier_spec=[
        _step("n_free", "free"),
        _step("n_restricted", "restricted"),
        _step("n_relaxed", "relaxed"),
        _step("pct", "relaxed"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P1", question="12", marks=8),
)
