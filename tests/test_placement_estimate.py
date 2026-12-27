"""The adults' algebra check (placement/estimate.py): what it asks, what counts as
right, and the band it gives."""

from __future__ import annotations

import json
from itertools import product
from pathlib import Path

import pytest

from placement.estimate import (
    BORDERLINE,
    EASY,
    KINDS,
    LIKELY,
    MARKS,
    MEDIUM,
    NOT_YET,
    WEIGHT,
    Answer,
    EstimateError,
    chances,
    estimate,
    item,
    medium_kinds,
    next_kind,
)
from srs.simulate import wrong

SKELETONS = Path(__file__).parent / "skeletons"


def _take(seed: int, right: set[str]) -> list[Answer]:
    answers: list[Answer] = []
    while (kind := next_kind(seed, answers)) is not None:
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


def test_a_seed_always_asks_the_same_and_seeds_differ():
    assert item("formula", 5) == item("formula", 5)
    assert len({item("formula", s).seed for s in range(1, 9)}) > 1
    assert {k for s in range(1, 40) for k in medium_kinds(s)} == set(MEDIUM)


def test_an_unknown_kind_is_refused():
    with pytest.raises(EstimateError):
        item("calculus", 1)


# ── the order ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("results", list(product((True, False), repeat=3)))
def test_the_medium_questions_are_for_those_with_at_most_one_easy_miss(results):
    right = {k for k, ok in zip(EASY, results) if ok}
    asked = [a.kind for a in _take(3, right)]
    medium = list(medium_kinds(3)) if len(right) >= 2 else []
    assert asked == [*EASY, *medium]


def test_answers_this_seed_cannot_have_are_refused():
    easy = _take(3, set())
    with pytest.raises(EstimateError):
        next_kind(3, easy[1:])
    with pytest.raises(EstimateError):  # stopped after the easy ones, yet goes on
        next_kind(3, [*easy, Answer(medium_kinds(3)[0], True)])


# ── the band ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "easy_missed, medium_right, band",
    [
        ((), 2, LIKELY),
        ((), 1, LIKELY),
        ((), 0, BORDERLINE),
        (("read_off",), 0, BORDERLINE),
        (("factorise",), 0, BORDERLINE),
        (("formula",), 0, NOT_YET),
        (("formula",), 1, LIKELY),
        (("read_off", "factorise"), 0, NOT_YET),
        (tuple(EASY), 0, NOT_YET),
    ],
)
def test_the_band_for_each_outcome(easy_missed, medium_right, band):
    right = (set(EASY) - set(easy_missed)) | set(medium_kinds(3)[:medium_right])
    assert estimate(_take(3, right)).band == band


def test_an_unfinished_or_repeated_check_has_no_estimate():
    full = _take(3, set(KINDS))
    for bad in ([], full[:2], full[:3], full[:4], [*full, full[0]]):
        with pytest.raises(EstimateError):
            estimate(bad)


@pytest.mark.parametrize("slip", [0.0, 0.1])
def test_the_ends_are_told_the_truth(slip):
    assert chances((), slip)[NOT_YET] == pytest.approx(1)
    assert chances(tuple(KINDS), slip)[LIKELY] > 0.95
    assert sum(chances(tuple(EASY), slip).values()) == pytest.approx(1)
