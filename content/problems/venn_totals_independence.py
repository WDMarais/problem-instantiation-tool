"""
A three-set Venn from its totals — ``venn_totals_independence`` (2024 Nov P1 Q11,
9 marks).

Printed: everyone is in at least one of three sets A, B and C; the total in each
set; the three "these two only" counts; and the "only" count of one set, the
key set K. The parts:

- **diagram** (11.1, 3): the centre from K's total (K's total less its only
  region and its two "these two only" regions), then the other two only regions
  the same way from their totals; the "these two only" counts are placed as
  given;
- **at_least_two** (11.2, 2): the regions in two or more sets over everyone (the
  sum of all seven regions);
- **independence** (11.3, 4): for a named pair X, Y, P(X) · P(Y) from the totals
  against P(X and Y) from the diagram, and the verdict.

**The draw.** Every region is drawn: the only regions 0 to 15, the "these two
only" regions 0 to 8 and the centre 0 to 6, so a region of 0 turns up at its
natural rate. K and the pair X, Y are each any of the three. Independence holds
for a pair at random only about one draw in a hundred, which would make the
verdict a free mark, so a third of the draws are made independent: regions are
redrawn until n(X and Y) · N = n(X) · n(Y). The source: K = T with T only 6, and
M, T not independent (22/40 × 16/40 = 11/50 against 7/40).

Engine-graded: the centre, the three only regions (one mark), the count in at
least two, everyone, P(X) · P(Y), P(X and Y) and the verdict. The placed "these
two only" counts and the product's set-up are hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict
from itertools import combinations

from content.steps import venn
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

SETS = ("a", "b", "c")
PAIRS = tuple("".join(p) for p in combinations(SETS, 2))  # ab, ac, bc
ONLY = range(0, 16)
TWO = range(0, 9)
CENTRE = range(0, 7)
INDEPENDENT_SHARE = 1 / 3
TRIES = 100_000


class NoIndependentDrawError(RuntimeError):
    """No independent diagram turned up within ``TRIES`` redraws."""


def _only(s: str) -> str:
    return f"{s}_only"


def _pair_regions(s: str) -> tuple[str, str]:
    """The two "these two only" regions set s shares."""
    return tuple(f"{p}_only" for p in PAIRS if s in p)


REGIONS = (*(_only(s) for s in SETS), *(f"{p}_only" for p in PAIRS), "abc")

OPS = {
    **venn.OPS,
    # the three only regions, in set order, as one answer
    "listed": lambda regions: (tuple(regions),),
}


def _asks(r, key: str, pair: str) -> tuple[Ask, ...]:
    """The three asks, each move's results read from ``r`` by name (``None``
    while the generator replays them)."""
    x, y = pair
    others = [s for s in SETS if s != key]
    diagram = [
        Move(
            "rest_of_set",
            {"total": f"n_{key}", "known": (_only(key), *_pair_regions(key))},
            {"abc": r["abc"]},
        ),
        *(
            Move(
                "rest_of_set",
                {"total": f"n_{s}", "known": (*_pair_regions(s), "abc")},
                {_only(s): r[_only(s)]},
            )
            for s in others
        ),
        Move(
            "listed", {"regions": tuple(_only(s) for s in SETS)}, {"onlys": r["onlys"]}
        ),
    ]
    return (
        Ask("diagram", tuple(diagram), answers=("abc", "onlys")),
        Ask(
            "at_least_two",
            (
                Move(
                    "count",
                    {"regions": (*(f"{p}_only" for p in PAIRS), "abc")},
                    {"n_two": r["n_two"]},
                ),
                Move("count", {"regions": REGIONS}, {"n_total": r["n_total"]}),
                Move(
                    "probability",
                    {"part": "n_two", "whole": "n_total"},
                    {"p_two": r["p_two"]},
                ),
            ),
            answers=("n_two", "n_total"),
        ),
        Ask(
            "independence",
            (
                Move(
                    "probability",
                    {"part": f"n_{x}", "whole": "n_total"},
                    {"p_x": r["p_x"]},
                ),
                Move(
                    "probability",
                    {"part": f"n_{y}", "whole": "n_total"},
                    {"p_y": r["p_y"]},
                ),
                Move("product", {"p": "p_x", "q": "p_y"}, {"product": r["product"]}),
                Move(
                    "count", {"regions": (f"{pair}_only", "abc")}, {"n_xy": r["n_xy"]}
                ),
                Move(
                    "probability",
                    {"part": "n_xy", "whole": "n_total"},
                    {"p_xy": r["p_xy"]},
                ),
                Move(
                    "verdict",
                    {"both": "p_xy", "product": "product"},
                    {"verdict": r["verdict"]},
                ),
            ),
            answers=("product", "p_xy", "verdict"),
        ),
    )


def _givens(p: dict) -> dict:
    key = p["key"]
    return {
        **{f"n_{s}": p[f"n_{s}"] for s in SETS},
        **{f"{q}_only": p[f"{q}_only"] for q in PAIRS},
        _only(key): p[_only(key)],
    }


def model(params: dict) -> ProblemModel:
    """The printed counts as a problem model."""
    return ProblemModel(
        "venn_totals_independence",
        _givens(params),
        _asks(params, params["key"], params["pair"]),
    )


def solve(drawn: dict) -> dict:
    """The printed counts with every move's result."""
    blank = ProblemModel(
        "venn_totals_independence",
        _givens(drawn),
        _asks(defaultdict(lambda: None), drawn["key"], drawn["pair"]),
    )
    return {**drawn, **replay(blank, OPS)}


def totals(regions: dict) -> dict:
    """Each set's total from its four regions."""
    return {
        f"n_{s}": regions[_only(s)]
        + sum(regions[r] for r in _pair_regions(s))
        + regions["abc"]
        for s in SETS
    }


def draw(regions: dict, key: str, pair: str) -> dict:
    """The printed counts for the given regions, key set and pair."""
    shown = {
        **totals(regions),
        **{f"{q}_only": regions[f"{q}_only"] for q in PAIRS},
        _only(key): regions[_only(key)],
    }
    return solve({**shown, "key": key, "pair": pair, "true_regions": dict(regions)})


def independent(regions: dict, pair: str) -> bool:
    """Whether the pair's sets are independent in these regions."""
    n = totals(regions)
    both = regions[f"{pair}_only"] + regions["abc"]
    return both * sum(regions.values()) == n[f"n_{pair[0]}"] * n[f"n_{pair[1]}"]


def _regions(rng: random.Random) -> dict:
    return {
        **{_only(s): rng.choice(ONLY) for s in SETS},
        **{f"{p}_only": rng.choice(TWO) for p in PAIRS},
        "abc": rng.choice(CENTRE),
    }


def _gen(rng: random.Random) -> dict:
    key, pair = rng.choice(SETS), rng.choice(PAIRS)
    want = rng.random() < INDEPENDENT_SHARE
    for _ in range(TRIES):
        regions = _regions(rng)
        if sum(regions.values()) == 0:
            continue  # nobody at all: no probabilities
        if not want or independent(regions, pair):
            return draw(regions, key, pair)
    raise NoIndependentDrawError(f"pair {pair}: none in {TRIES} draws")


def source_params() -> dict:
    """The source's numbers (2024 Nov P1 Q11) with M, T, G as A, B, C: M only 11,
    T only 6, G only 9; M and T only 5, M and G only 4, T and G only 3; all three
    2. T's only count is printed; M and T are tested."""
    regions = {
        "a_only": 11,
        "b_only": 6,
        "c_only": 9,
        "ab_only": 5,
        "ac_only": 4,
        "bc_only": 3,
        "abc": 2,
    }
    return draw(regions, "b", "ab")


def _step(kind: str, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part}


venn_totals_independence = Problem(
    id="venn_totals_independence",
    type_id="venn_totals_independence",
    name="A three-set Venn from its totals: diagram, at least two, independence",
    artifact_type="practice",
    problem_spec=_gen,
    # seven answer marks of the 9; the placed pair counts and the product's set-up
    # by hand
    verifier_spec=[
        _step("symbolic_equality", "abc", "diagram"),
        _step("symbolic_equality", "onlys", "diagram"),
        _step("symbolic_equality", "n_two", "at_least_two"),
        _step("symbolic_equality", "n_total", "at_least_two"),
        _step("symbolic_equality", "product", "independence"),
        _step("symbolic_equality", "p_xy", "independence"),
        _step("exact_equality", "verdict", "independence"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P1", question="11", marks=9),
)
