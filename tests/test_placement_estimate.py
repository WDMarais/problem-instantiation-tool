"""The adults' algebra check (placement/estimate.py): what it asks, what counts as
right, and the band it gives."""

from __future__ import annotations

import json
import re
from itertools import combinations, product
from pathlib import Path

import pytest
import sympy

from placement.estimate import (
    BORDERLINE,
    EASY,
    HALF,
    KINDS,
    LIKELY,
    MARKS,
    MEDIUM,
    MOST,
    NOT_ASKED,
    NOT_YET,
    RIGHT,
    WEIGHT,
    WRONG,
    Answer,
    EstimateError,
    band_of,
    chances,
    estimate,
    item,
    next_kind,
)
from srs.simulate import wrong
from worksheets.variants import variant

SKELETONS = Path(__file__).parent / "skeletons"


def _take(right: set[str]) -> list[Answer]:
    answers: list[Answer] = []
    while (kind := next_kind(answers)) is not None:
        answers.append(Answer(kind, kind in right))
    return answers


# ── the marks ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "paper, file",
    [
        ("2025 May/June P1", "2025_mayjune_p1.json"),
        ("2025 November P1", "2025_nov_p1.json"),
    ],
)
def test_the_marks_are_the_papers_question_1(paper, file):
    """Numbers only: Question 1's slots, as a multiset of marks."""
    slots = json.loads((SKELETONS / file).read_text())["slots"]
    q1 = [s["marks"] for s in slots if s["number"].startswith("1.")]
    assert sorted(MARKS[paper].values()) == sorted(q1)


def test_the_weights_are_shares_and_the_easy_ones_are_about_a_quarter():
    assert sum(WEIGHT.values()) == pytest.approx(1)
    assert sum(WEIGHT[k] for k in EASY) == pytest.approx(37 / 151)


# ── the questions ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("kind", KINDS)
def test_a_final_answer_alone_is_marked_right_and_wrong(kind):
    drawn = set()
    for seed in range(1, 13):
        it = item(kind, seed)
        drawn.add(it.problem_id)
        right = it.expected()
        assert it.passed(right), it
        assert not it.passed({})
        for name, value in right.items():  # one part wrong, or left out, is a miss
            assert not it.passed({**right, name: wrong(value, value)}), it
            assert not it.passed({n: v for n, v in right.items() if n != name})
    assert drawn == set(KINDS[kind].answers), "a family is never drawn"


def test_the_simultaneous_question_is_quick():
    """Read from the printed equations: y = mx + k and y = x^2 + px + q, whole numbers
    up to 10 there, in the quadratic that is left, and in the answers."""
    x, y = sympy.symbols("x y")
    for seed in range(1, 101):
        it = item("simultaneous", seed)
        printed = variant(it.problem_id, it.seed).display_math
        line, curve = (
            sympy.sympify(re.sub(r"(\d) x", r"\1*x", side).replace("^{2}", "**2"))
            for side in re.findall(r"y = (.*?)(?: \\quad|$)", printed)
        )
        left = sympy.Poly(curve - line, x)
        assert left.degree() == 2 and left.LC() == 1, printed
        points = sympy.solve([y - line, y - curve], [x, y])
        assert len(points) == 2 and it.passed({it.names[0]: frozenset(points)})
        numbers = [
            *sympy.Poly(line, x).coeffs(),
            *sympy.Poly(curve, x).coeffs(),
            *left.coeffs(),
            *(v for point in points for v in point),
        ]
        assert all(n.is_integer and abs(n) <= 10 for n in numbers), printed


def test_a_seed_always_asks_the_same_and_seeds_differ():
    assert item("formula", 5) == item("formula", 5)
    assert len({item("formula", s).seed for s in range(1, 9)}) > 1


def test_an_unknown_kind_is_refused():
    with pytest.raises(EstimateError):
        item("calculus", 1)


# ── the order ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("results", list(product((True, False), repeat=3)))
def test_the_medium_questions_are_for_those_with_at_most_one_easy_miss(results):
    right = {k for k, ok in zip(EASY, results) if ok}
    asked = [a.kind for a in _take(right)]
    assert asked == [*EASY, *(MEDIUM if len(right) >= 2 else [])]


def test_answers_the_check_cannot_have_are_refused():
    easy = _take(set())
    with pytest.raises(EstimateError):
        next_kind(easy[1:])
    with pytest.raises(EstimateError):  # stopped after the easy ones, yet goes on
        next_kind([*easy, Answer(next(iter(MEDIUM)), True)])


# ── the band ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "right, band",
    [
        (set(), NOT_YET),
        ({"formula"}, NOT_YET),
        ({"read_off", "factorise"}, NOT_YET),
        (set(EASY), BORDERLINE),
        ({*EASY, "exponential"}, LIKELY),  # the medium kind with the fewest marks
        ({"read_off", "factorise", "exponential"}, BORDERLINE),
        ({*EASY, "inequality"}, LIKELY),
        ({*EASY, "inequality", "surd"}, HALF),
        (set(KINDS) - {"simultaneous"}, HALF),  # one miss, of the most marks
        (set(KINDS) - {"factorise"}, MOST),
        (set(KINDS), MOST),
    ],
)
def test_the_band_for_each_outcome(right, band):
    assert estimate(_take(right)).band == band


def test_without_slips_anyone_who_gets_the_medium_questions_is_told_the_truth():
    for n in range(len(KINDS) + 1):
        for knows in combinations(KINDS, n):
            true = band_of(sum(WEIGHT[k] for k in knows))
            told = estimate(_take(set(knows))).band
            if len(EASY.keys() & set(knows)) >= 2:
                assert told == true, knows
            else:  # stopped early: what wasn't asked isn't credited
                assert told == NOT_YET, knows


def test_the_result_says_how_each_kind_went():
    assert estimate(_take({"formula"})).kinds == {
        "read_off": WRONG,
        "factorise": WRONG,
        "formula": RIGHT,
        **dict.fromkeys(MEDIUM, NOT_ASKED),
    }
    kinds = estimate(_take(set(KINDS) - {"surd"})).kinds
    assert kinds == {k: WRONG if k == "surd" else RIGHT for k in KINDS}


def test_an_unfinished_or_repeated_check_has_no_estimate():
    full = _take(set(KINDS))
    for bad in ([], full[:2], full[:3], full[:4], [*full, full[0]]):
        with pytest.raises(EstimateError):
            estimate(bad)


@pytest.mark.parametrize("slip", [0.0, 0.1])
def test_the_ends_are_told_the_truth(slip):
    assert chances((), slip)[NOT_YET] == pytest.approx(1)
    assert sum(chances(tuple(KINDS), slip)[b] for b in (MOST, HALF, LIKELY)) > 0.95
    assert sum(chances(tuple(EASY), slip).values()) == pytest.approx(1)
