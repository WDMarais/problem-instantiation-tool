"""
The adults' algebra check, "can you still do matric algebra?": a few whole questions
and a band for how much of Paper 1's Question 1 the person could still get.

It estimates marks. ``placement.search`` is the other half: it finds which moves are
missing, takes 20-odd items, and is the follow-up for someone who wants to know.

The questions come in two stages:

1. **Easy**, one of each kind: the start of every Question 1, and what candidates
   answer best. Together they are about a quarter of its marks.
2. **Medium**, two kinds out of four, only for someone with at most one easy miss, so
   nobody who is struggling gets a longer test. They stand for all four kinds' marks.

Only the final answer is typed, and it is right or wrong. A real memo also pays for
steps, so the estimate leans low; so does counting a stage that was not reached as 0.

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
from itertools import combinations, product
from typing import Any

from content.model_catalogue import MODELS
from placement.next_lines import NextLines, grade, next_lines
from placement.probes import in_scope
from problem_instantiation_tool.exceptions import ProblemEngineError
from worksheets.variants import variant


class EstimateError(ProblemEngineError):
    """Answers that this seed's check can't have given, or no draw in scope."""


@dataclass(frozen=True)
class Kind:
    """A kind of question. ``answers``: each family it is drawn from, with the results
    that are its final answer."""

    title: str
    answers: dict[str, tuple[str, ...]]


EASY: dict[str, Kind] = {
    "read_off": Kind(
        "solve a product that is already 0", {"factorised_roots": ("roots",)}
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

LIKELY = "likely"
BORDERLINE = "borderline"
NOT_YET = "not_yet"

PASS_MARK = 0.30
_BORDERLINE_FROM = PASS_MARK / 2  # ours: step marks and a little revision can close it

_MEDIUM_ASKED = 2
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


def medium_kinds(seed: int) -> tuple[str, ...]:
    """The medium kinds this seed asks, if it gets that far."""
    return tuple(random.Random(f"{seed}|medium").sample(list(MEDIUM), _MEDIUM_ASKED))


def _goes_on(answers: Collection[Answer]) -> bool:
    misses = sum(a.kind in EASY and not a.passed for a in answers)
    return misses <= _EASY_MISSES_ALLOWED


def next_kind(seed: int, answers: Sequence[Answer]) -> str | None:
    """The kind to ask after ``answers``, or None when the check is over."""
    order = (*EASY, *medium_kinds(seed))
    given = tuple(a.kind for a in answers)
    if given != order[: len(given)] or (
        len(given) > len(EASY) and not _goes_on(answers)
    ):
        raise EstimateError(f"seed {seed} asks {order} in turn, not {given}")
    if len(given) == len(order):
        return None
    if len(given) >= len(EASY) and not _goes_on(answers):
        return None
    return order[len(given)]


@dataclass(frozen=True)
class Estimate:
    """``share``: the part of Question 1's marks the answers point to, 0 to 1. Show the
    ``band``, not the share: at most five questions can't support a percentage."""

    band: str
    share: float


def band_of(share: float) -> str:
    """The band for a share of Question 1's marks."""
    if share >= PASS_MARK:
        return LIKELY
    return BORDERLINE if share >= _BORDERLINE_FROM else NOT_YET


def estimate(answers: Collection[Answer]) -> Estimate:
    """The estimate from a finished check: each easy kind's marks if it was right, and
    all the medium marks times the part of the medium questions that were right."""
    right = {a.kind for a in answers if a.passed}
    medium = [a for a in answers if a.kind in MEDIUM]
    if len({a.kind for a in answers}) != len(answers) or not (
        EASY.keys() <= {a.kind for a in answers} <= KINDS.keys()
    ):
        raise EstimateError("needs one answer for each easy kind, and none twice")
    if len(medium) != (_MEDIUM_ASKED if _goes_on(answers) else 0):
        raise EstimateError(f"the check is not finished: {len(medium)} medium answers")
    share = sum(WEIGHT[k] for k in EASY if k in right)
    if medium:
        part = sum(a.passed for a in medium) / len(medium)
        share += part * sum(WEIGHT[k] for k in MEDIUM)
    return Estimate(band_of(share), share)


def chances(knows: Collection[str], slip: float = 0.0) -> dict[str, float]:
    """The exact chance of each band for someone who gets the kinds in ``knows`` right
    (but for a ``slip``) and the others wrong, over every choice of medium kinds."""
    out = dict.fromkeys((LIKELY, BORDERLINE, NOT_YET), 0.0)

    def runs(kinds: Sequence[str]) -> list[tuple[float, list[Answer]]]:
        rows = []
        for results in product((True, False), repeat=len(kinds)):
            p = 1.0
            for k, ok in zip(kinds, results):
                does = 1 - slip if k in knows else 0.0
                p *= does if ok else 1 - does
            rows.append((p, [Answer(k, ok) for k, ok in zip(kinds, results)]))
        return rows

    pairs = list(combinations(MEDIUM, _MEDIUM_ASKED))
    for p, easy in runs(list(EASY)):
        if not _goes_on(easy):
            out[estimate(easy).band] += p
            continue
        for pair in pairs:
            for q, medium in runs(pair):
                out[estimate([*easy, *medium]).band] += p * q / len(pairs)
    return out


def report(slip: float) -> str:
    """What people who know given kinds are told, against the marks those kinds are."""
    people: list[tuple[str, tuple[str, ...]]] = [
        ("nothing", ()),
        ("factors only", ("read_off", "factorise")),
        ("the formula only", ("formula",)),
        ("all the easy ones", tuple(EASY)),
        *((f"easy + {k}", (*EASY, k)) for k in MEDIUM),
        *(
            (f"easy, {a} + {b}", (*EASY, a, b))
            for a, b in combinations(MEDIUM, _MEDIUM_ASKED)
        ),
        ("all of them", tuple(KINDS)),
    ]
    lines = [
        f"slip {slip}",
        "",
        "| knows | share of Q1 | so really | told likely | borderline | not yet |",
        "|---|---|---|---|---|---|",
    ]
    for name, knows in people:
        share = sum(WEIGHT[k] for k in knows)
        told = " | ".join(f"{p:.0%}" for p in chances(knows, slip).values())
        lines.append(f"| {name} | {share:.0%} | {band_of(share)} | {told} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--slip", type=float, default=0.0)
    print(report(ap.parse_args().slip), end="")


if __name__ == "__main__":
    main()
