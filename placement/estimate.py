"""
The adults' algebra check, "can you still do matric algebra?": a few whole questions
and a band for how much of Paper 1's Question 1 the person could still get.

It estimates marks. ``placement.search`` is the other half: it finds which moves are
missing, takes 20-odd items, and is the follow-up for someone who wants to know.

The questions come in two stages:

1. **Easy**, one of each kind: the start of every Question 1, and what candidates
   answer best. Together they are about a quarter of its marks.
2. **Medium**, one of each of the other four kinds, only for someone with at most one
   easy miss, so nobody who is struggling gets a longer test.

Only the final answer is typed, and it is right or wrong. A real memo also pays for
steps, so the estimate leans low; so does counting a stage that was not reached as 0.

"Likely" means 30% to half of Question 1, a bare pass in one topic. A page must say
that; "half" and "most" are above it, so nobody who got nearly everything right is told
only that they'd pass. No band is a reason for a student to stop revising, or a sign
that a parent could teach it. ``Estimate.kinds`` has what to say next: which kinds
were right, and which to practise.

``MARKS`` is Question 1 of the six papers from 2023 to 2025, by kind. Which kinds are
easy is from the DBE's diagnostic reports and the Eastern Cape chief markers' reports:

- The DBE's averages stop at 1.1, 1.2, 1.3 (Nov 2023: 84, 62, 32%; 2024: 74, 90, 6%;
  2025: 70, 55%), so they can't rank the questions inside 1.1.
- The chief markers' comments do: 1.1.1 and 1.1.2 (by factors, by the formula) are
  "well answered" in 2024 and 2025; the inequality, exponential and surd are not.

Those candidates were in matric. Adults forget unevenly, and nobody has yet done both
this and a real paper, so the bands are provisional.

The state is the seed and the answers so far, so it fits in a link. Nothing here knows
of a page. Board: placement-test.md, "The adults' door".

``uv run python -m placement.estimate [--slip P]`` prints how often people who know
given kinds land in each band.
"""

from __future__ import annotations

import argparse
import random
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from itertools import product
from typing import Any

from content.model_catalogue import MODELS
from placement.next_lines import NextLines, grade, next_lines
from placement.probes import in_scope
from problem_instantiation_tool.exceptions import ProblemEngineError
from worksheets.variants import variant


class EstimateError(ProblemEngineError):
    """Answers the check can't have given, an unknown kind, or no draw in scope."""


@dataclass(frozen=True)
class Kind:
    """A kind of question. ``answers``: each family it is drawn from, with the results
    that are its final answer."""

    title: str
    answers: dict[str, tuple[str, ...]]


EASY: dict[str, Kind] = {
    "read_off": Kind(
        "solve an equation that is already in factors", {"factorised_roots": ("roots",)}
    ),
    "factorise": Kind(
        "solve a quadratic by factorising",
        {"quadratic_factor": ("roots",), "monic_factorise": ("roots",)},
    ),
    "formula": Kind(
        "solve a quadratic with the formula, to 2 decimals",
        {"quadratic_formula": ("root_small", "root_large")},
    ),
}

MEDIUM: dict[str, Kind] = {
    "inequality": Kind(
        "solve a quadratic inequality", {"quadratic_inequality": ("solution_set",)}
    ),
    "exponential": Kind(
        "solve an exponential equation",
        {
            "exponential_equation": ("x_roots",),
            "exponential_equation_split": ("x_roots",),
            "exponential_equation_lead": ("x_roots",),
            "exponential_common_base": ("x_answer",),
        },
    ),
    "surd": Kind("solve an equation with a surd", {"surd_equation": ("valid_roots",)}),
    # Only the papers' usual shape: a line and a quadratic in both letters.
    "simultaneous": Kind(
        "solve simultaneous equations, one of them quadratic",
        {"nonlinear_simultaneous_conic": ("solution_pairs",)},
    ),
}

KINDS = EASY | MEDIUM

OTHER = "other"  # 1.3 and its like: the hardest marks, never asked and never credited

MARKS: dict[str, dict[str, int]] = {
    "2023 May/June P1": {
        "factorise": 3,
        "formula": 4,
        "inequality": 4,
        "surd": 4,
        "simultaneous": 6,
        OTHER: 3,
    },
    "2023 November P1": {
        "factorise": 3,
        "formula": 4,
        "surd": 4,
        "inequality": 4,
        "simultaneous": 5,
        OTHER: 4,
    },
    "2024 May/June P1": {
        "factorise": 2,
        "formula": 3,
        "inequality": 4,
        "exponential": 4,
        "surd": 5,
        "simultaneous": 5,
        OTHER: 3,
    },
    "2024 November P1": {
        "read_off": 2,
        "formula": 4,
        "inequality": 4,
        "exponential": 5,
        "surd": 4,
        "simultaneous": 5,
        OTHER: 3,
    },
    "2025 May/June P1": {
        "factorise": 3,
        "formula": 3,
        "exponential": 3,
        "inequality": 3,
        "surd": 4,
        "simultaneous": 6,
        OTHER: 3,
    },
    "2025 November P1": {
        "read_off": 2,
        "formula": 4,
        "inequality": 4,
        "exponential": 4,
        "surd": 5,
        "simultaneous": 6,
    },
}

_TOTAL = sum(sum(q.values()) for q in MARKS.values())
WEIGHT: dict[str, float] = {
    k: sum(q.get(k, 0) for q in MARKS.values()) / _TOTAL for k in (*KINDS, OTHER)
}
"""Each kind's share of Question 1's marks, over the six papers."""

MOST = "most"
HALF = "half"
LIKELY = "likely"
BORDERLINE = "borderline"
NOT_YET = "not_yet"
BANDS = (MOST, HALF, LIKELY, BORDERLINE, NOT_YET)

PASS_MARK = 0.30
_HALF_FROM = 0.50
_MOST_FROM = 0.80  # all seven right is 89%: the hardest marks are never credited
_BORDERLINE_FROM = PASS_MARK / 2  # ours: step marks and a little revision can close it

_EASY_MISSES_ALLOWED = 1
_DRAWS = 100
_LAST_SEED = 9999  # the seeds a page can have


@dataclass(frozen=True)
class Answer:
    """How the question of this ``kind`` went."""

    kind: str
    passed: bool


@dataclass(frozen=True)
class Item:
    """One whole question: ``problem_id``'s draw at ``seed``. ``names`` are the results
    to type, its final answer."""

    kind: str
    problem_id: str
    seed: int
    names: tuple[str, ...]
    whole: NextLines

    def expected(self) -> dict[str, Any]:
        """The model's final answer."""
        values = self.whole.expected()
        return {n: values[n] for n in self.names}

    def passed(self, typed: dict[str, Any]) -> bool:
        """Whether every part of the final answer is right (typed values by result
        name, parsed). A blank is a miss."""
        verdicts = grade(self.whole, MODELS[self.problem_id].ops, typed)
        status = {v.name: v.status for v in verdicts}
        return all(status[n] == "correct" for n in self.names)


def item(kind: str, seed: int) -> Item:
    """The question of this kind in the check with this ``seed``."""
    if kind not in KINDS:
        raise EstimateError(f"no kind {kind!r} (kinds: {list(KINDS)})")
    rng = random.Random(f"{seed}|{kind}")
    pid, names = rng.choice(list(KINDS[kind].answers.items()))
    for _ in range(_DRAWS):
        at = rng.randint(1, _LAST_SEED)
        if in_scope(pid, at):
            model = MODELS[pid].model(variant(pid, at).params)
            ask = model.asks[-1]
            whole = next_lines(model, ask.key, 0, len(ask.moves) - 1)
            return Item(kind, pid, at, names, whole)
    raise EstimateError(f"{pid}: no draw in scope in {_DRAWS} tries from seed {seed}")


def _goes_on(answers: Collection[Answer]) -> bool:
    misses = sum(a.kind in EASY and not a.passed for a in answers)
    return misses <= _EASY_MISSES_ALLOWED


def next_kind(answers: Sequence[Answer]) -> str | None:
    """The kind to ask after ``answers``, or None when the check is over."""
    order = tuple(KINDS)
    given = tuple(a.kind for a in answers)
    n = len(given)
    if given != order[:n] or (n > len(EASY) and not _goes_on(answers)):
        raise EstimateError(f"the check asks {order} in turn, not {given}")
    if n == len(order) or (n >= len(EASY) and not _goes_on(answers)):
        return None
    return order[n]


RIGHT = "right"
WRONG = "wrong"
NOT_ASKED = "not_asked"


@dataclass(frozen=True)
class Estimate:
    """``share``: the part of Question 1's marks the answers point to, 0 to 1. Show the
    ``band``, not the share: seven questions can't support a percentage. ``kinds``:
    every kind in the order asked, as ``RIGHT``, ``WRONG`` or ``NOT_ASKED``."""

    band: str
    share: float
    kinds: dict[str, str]


def band_of(share: float) -> str:
    """The band for a share of Question 1's marks."""
    if share >= _MOST_FROM:
        return MOST
    if share >= _HALF_FROM:
        return HALF
    if share >= PASS_MARK:
        return LIKELY
    return BORDERLINE if share >= _BORDERLINE_FROM else NOT_YET


def estimate(answers: Sequence[Answer]) -> Estimate:
    """The estimate from a finished check: the marks of the kinds that were right."""
    if (kind := next_kind(answers)) is not None:
        raise EstimateError(f"the check is not finished: {kind} is next")
    went = {a.kind: RIGHT if a.passed else WRONG for a in answers}
    kinds = {k: went.get(k, NOT_ASKED) for k in KINDS}
    share = sum(WEIGHT[k] for k, how in kinds.items() if how == RIGHT)
    return Estimate(band_of(share), share, kinds)


def chances(knows: Collection[str], slip: float = 0.0) -> dict[str, float]:
    """The exact chance of each band for someone who gets the kinds in ``knows`` right
    (but for a ``slip``) and the others wrong."""
    out = dict.fromkeys(BANDS, 0.0)

    def walk(answers: list[Answer], p: float) -> None:
        kind = next_kind(answers)
        if kind is None:
            out[estimate(answers).band] += p
            return
        does = 1 - slip if kind in knows else 0.0
        for ok, chance in ((True, does), (False, 1 - does)):
            if chance:
                walk([*answers, Answer(kind, ok)], p * chance)

    walk([], 1.0)
    return out


def report(slip: float) -> str:
    """What people who know given kinds are told, against the marks those kinds are:
    every set of kinds."""
    lines = [
        f"slip {slip}",
        "",
        f"| knows | share of Q1 | so really | told {' | '.join(BANDS)} |",
        "|---|---|---|" + "---|" * len(BANDS),
    ]
    for bits in product((False, True), repeat=len(KINDS)):
        knows = [k for k, on in zip(KINDS, bits) if on]
        share = sum(WEIGHT[k] for k in knows)
        told = " | ".join(f"{p:.0%}" for p in chances(knows, slip).values())
        name = ", ".join(knows) or "nothing"
        lines.append(f"| {name} | {share:.0%} | {band_of(share)} | {told} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--slip", type=float, default=0.0)
    print(report(ap.parse_args().slip), end="")


if __name__ == "__main__":
    main()
