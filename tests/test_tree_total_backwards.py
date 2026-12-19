"""
``tree_total_backwards`` (2025 November P1 11.2): total probability solved
backwards from a conditional ratio and the total, to a count.

The generator's answers are never trusted: N, r, t, q and the day asked are read
off the printed card, and the count is found by trying every whole count 0 … N on
that day and keeping the one whose tree totals q — no algebra, no division by
r·t + 1 − r. Every mark is round-tripped through the verifier, and the F1
predicate is exercised both ways. Numbers only.
"""

import random
import re

import pytest
import sympy

from content.problems.tree_total_backwards import (
    CONTEXTS,
    _gen,
    tree_total_backwards,
)
from content.scope.tree_total_backwards import tree_total_backwards_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.probability import template_tree_total_backwards

_SEEDS = range(200)
_ID = tree_total_backwards.id
_TIMES = {"twice": 2, "three times": 3, "four times": 4}


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: tree_total_backwards}))


def _read(params):
    """N, r, t, q and whether the larger branch's day is asked, off the card."""
    text = template_tree_total_backwards(params).instruction
    c = CONTEXTS[params["context"]]
    n = int(re.search(r", (\d+) people", text).group(1))
    r = sympy.Rational(int(re.search(r"is (\d+)%", text).group(1)), 100)
    t = _TIMES[re.search(r"is (twice|three times|four times) the", text).group(1)]
    a, b = re.search(r"\$\\frac\{(\d+)\}\{(\d+)\}\$", text).groups()
    q = sympy.Rational(int(a), int(b))
    asked_yes = text.endswith(f"sold on {c['yes']}.")
    return n, r, t, q, asked_yes


def _solve(params):
    """The count recomputed from what the card prints, by trying every count."""
    n, r, t, q, asked_yes = _read(params)
    hits = []
    for count in range(n + 1):
        big = sympy.Rational(count, n) if asked_yes else t * sympy.Rational(count, n)
        small = big / t
        if big <= 1 and r * big + (1 - r) * small == q:
            hits.append(count)
    (count,) = hits
    return count


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        assert _solve(p) == p["count"], seed


class _Picker(random.Random):
    """Feeds the source's numbers to the draw: 75%, three times, 7/12, 120
    people, the non-rainy day, the kiosk."""

    def __init__(self):
        super().__init__(0)
        self._range = [75, 0]  # r, then the context index

    def randrange(self, *args):
        return self._range.pop(0)

    def randint(self, a, b):
        return {(2, 4): 3, (2, 12): 12, (1, 11): 7}[(a, b)]

    def choice(self, seq):
        return 120 if 120 in seq else "no"


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q11.2 (numbers only): 120 people, 75%, three times, 7/12;
    # x = 7/30, 28 on a non-rainy day
    p = _gen(_Picker())
    assert (p["n_people"], p["x"], p["count"]) == (120, sympy.Rational(7, 30), 28)
    assert _solve(p) == 28


def test_both_days_and_every_multiple_are_asked():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in _SEEDS]
    assert {p["day"] for p in ps} == {"yes", "no"}
    assert {p["t"] for p in ps} == {2, 3, 4}
    assert {p["context"] for p in ps} == set(range(len(CONTEXTS)))


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        r = inst.verifier.rate(
            SolutionAttempt(steps=[SubmittedStep(inst.params["count"])])
        )
        assert r.marks_awarded == r.marks_possible == 1, seed


def test_the_wrong_day_loses_the_mark():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        p = inst.params
        other = p["x"] * p["n_people"] * (1 if p["day"] == "yes" else p["t"])
        r = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(other)]))
        assert r.marks_awarded == 0, seed


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert tree_total_backwards_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"q": sympy.Rational(99, 100), "t": 4}, "not a probability"),
        ({"n_people": 7}, "not whole"),
        ({"t": 1}, "at least 2"),
        ({"r": sympy.Integer(1)}, "strictly between"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_tree(changes, why):
    inst = _eng().instantiate(_ID, seed=0)
    reasons = tree_total_backwards_in_scope(_with(inst, **changes))
    assert any(why in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_tree_total_backwards
