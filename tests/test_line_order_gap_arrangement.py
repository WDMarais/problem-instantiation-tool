"""
line_order_gap_arrangement (2025 November P1 11.3): n competitors finish with no
ties; B straight after A, then m or more between A and B.

The generator's answers are never trusted. The counts are re-read from the printed
n and m by listing every finishing order for small n, and for every draw by a
running product and a direct probability: A's place is uniform, B's uniform on the
rest, and the chance is counted place by place. Every mark is round-tripped through
the verifier, and the F1 predicate is exercised both ways. Numbers only.
"""

import itertools
import re
from collections import defaultdict

import pytest
import sympy

from content.problems import line_order_gap_arrangement as module
from content.problems.line_order_gap_arrangement import line_order_gap_arrangement
from content.scope.line_order_gap_arrangement import line_order_gap_arrangement_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.probability import template_line_order_gap_arrangement

_ID = line_order_gap_arrangement.id
_WORDS = {
    w: i
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten".split()
    )
}


def _all(n=200):
    eng = Engine(registry=InMemoryRegistry({_ID: line_order_gap_arrangement}))
    return [(s, eng.instantiate(_ID, seed=s)) for s in range(n)]


def _printed(inst):
    """n and m read off the card, not the params."""
    card = template_line_order_gap_arrangement(inst.params)
    n = int(card.instruction.split()[0])
    ask = card.subparts[1].instruction
    m = re.search(r"that (\w+) or more", ask)
    m = 1 if m is None else _WORDS[m.group(1)]
    return n, m


def _solve(n, m):
    """The three graded answers from n and m, without rows or blocks."""
    fact = 1
    for i in range(2, n + 1):
        fact *= i
    chance = sum(
        sympy.Rational(1, n) * sympy.Rational(1, n - 1)
        for a in range(n)
        for b in range(n)
        if b - a - 1 >= m
    )
    return fact // n, chance * fact, chance


def _listed(n, m):
    """All three by listing every finishing order; A is 0 and B is 1."""
    perms = list(itertools.permutations(range(n)))
    block = sum(1 for q in perms if q.index(1) == q.index(0) + 1)
    hits = sum(1 for q in perms if q.index(1) - q.index(0) - 1 >= m)
    return block, hits, sympy.Rational(hits, len(perms))


def _results(n, m):
    blank = ProblemModel(
        "line_order_gap_arrangement",
        {"n": n, "m": m},
        module._asks(defaultdict(lambda: None)),
    )
    return replay(blank, module.OPS)


def test_every_answer_matches_an_independent_solve_from_the_card():
    for seed, inst in _all():
        p = inst.params
        assert _solve(*_printed(inst)) == (p["block"], p["event"], p["p_at_least"])
        assert _printed(inst) == (p["n"], p["m"]), seed


def test_the_ops_agree_with_listing_every_order():
    for n in range(3, 8):
        for m in range(1, n - 1):
            r = _results(n, m)
            assert (r["block"], r["event"], r["p_at_least"]) == _listed(n, m), (n, m)


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q11.3: 8 runners, 2 or more between; 5 040, 15 × 6!, 15/56
    r = _results(8, 2)
    assert r["block"] == 5040
    assert r["positions"] == 15
    assert r["event"] == 15 * 720
    assert r["p_at_least"] == sympy.Rational(15, 56)


def test_every_gap_the_line_has_room_for_is_drawn():
    seen = {(i.params["n"], i.params["m"]) for _, i in _all(600)}
    assert {m for n, m in seen if n == 8} == set(range(1, 7))
    assert {n for n, _ in seen} == set(range(6, 13))


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def test_full_marks_round_trip():
    for seed, inst in _all(40):
        p = inst.params
        r = _rate(inst, p["block"], p["event"], p["p_at_least"])
        assert r.marks_awarded == r.marks_possible == 5, seed


def test_the_unordered_slip_loses_the_marks_it_should():
    # × 2 for the pair's order is the sibling's move, wrong here
    _, inst = _all(1)[0]
    p = inst.params
    r = _rate(inst, 2 * p["block"], 2 * p["event"], 2 * p["p_at_least"])
    assert r.marks_awarded == 0


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert line_order_gap_arrangement_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"m": 0}, "nothing between"),
        ({"m": 7, "n": 8}, "no room"),
        ({"n": 2}, "at least 3"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_line(changes, why):
    _, inst = _all(1)[0]
    reasons = line_order_gap_arrangement_in_scope(_with(inst, **changes))
    assert any(why in r for r in reasons), reasons


def test_the_predicate_catches_the_unordered_count():
    _, inst = _all(1)[0]
    p = inst.params
    reasons = line_order_gap_arrangement_in_scope(
        _with(inst, event=2 * p["event"], p_at_least=2 * p["p_at_least"])
    )
    assert len(reasons) == 2, reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_line_order_gap_arrangement
