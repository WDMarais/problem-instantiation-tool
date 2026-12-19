"""
``two_way_independent_cell`` (2025 November P1 11.1): a two-way table with
independent events; a missing total shown, then a probability.

The generator's answers are never trusted: the second group's counts and the
grand total are read off the printed table, and e is found by trying every
whole e from 1 to N against independence in its cross-product form — the
first group's counts a, b against the second's, a·m₂ = b·m₁ — not the product
rule the memo uses. The printed e must be the one found, and b and the
probability follow by counting. Every mark is round-tripped through the
verifier, and the F1 predicate is exercised both ways. Numbers only.
"""

import re
from fractions import Fraction

import pytest
import sympy

from content.problems.two_way_independent_cell import (
    CONTEXTS,
    source_params,
    two_way_independent_cell,
)
from content.scope.two_way_independent_cell import two_way_independent_cell_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.probability import template_two_way_independent_cell

_SEEDS = range(200)
_ID = two_way_independent_cell.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: two_way_independent_cell}))


def _read(params):
    card = template_two_way_independent_cell(params)
    rows = card.display_math.split(r"\hline")
    m1, m2 = (int(v) for v in re.findall(r"& (\d+)", rows[3]))
    (n,) = (int(v) for v in re.findall(r"& (\d+)", rows[4]))
    shown_e = int(re.search(r"\$e = (\d+)\$", card.subparts[0].instruction).group(1))
    return m1, m2, n, shown_e


def _solve(params):
    """(e, b, P(group 1 and choice 2)) from the printed numbers."""
    m1, m2, n, _ = _read(params)
    found = [e for e in range(1, n) if (e - m1) * m2 == ((n - e) - m2) * m1]
    assert len(found) == 1, found
    e = found[0]
    b = (n - e) - m2
    return e, b, Fraction(b, n)


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        e, b, prob = _solve(p)
        assert e == _read(p)[3] == p["col1"], seed
        assert (b, prob) == (p["b"], Fraction(str(p["p_answer"]))), seed


def test_every_cell_is_at_least_one():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        m1, m2, n, e = _read(p)
        assert min(e - m1, n - e - m2, m1, m2) >= 1, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 11.1 (numbers only): 36, 54, N = 210; e = 84; d = 126,
    # b = 72; 72/210 = 12/35
    p = source_params()
    assert _read(p) == (36, 54, 210, 84)
    assert _solve(p) == (84, 72, Fraction(12, 35))


def test_both_contexts_are_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in _SEEDS]
    assert {p["context"] for p in ps} == set(range(len(CONTEXTS)))


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def _answers(p):
    return [p["p_joint"], p["p_row"], p["b"], p["p_answer"]]


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        r = _rate(inst, *_answers(inst.params))
        assert r.marks_awarded == r.marks_possible == 4, seed


def test_the_unsimplified_count_over_n_earns_the_mark():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    answers = _answers(p)
    answers[3] = sympy.Rational(p["b"], p["total"])  # equal however written
    assert _rate(inst, *answers).marks_awarded == 4


def test_the_conditional_for_the_joint_loses_that_mark():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    answers = _answers(p)
    answers[3] = sympy.Rational(p["b"], p["c"])  # b over group 1, not over N
    assert _rate(inst, *answers).marks_awarded == 3


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert two_way_independent_cell_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


def _source():
    return _with(_eng().instantiate(_ID, seed=0), **source_params())


def test_the_predicate_passes_the_source():
    assert two_way_independent_cell_in_scope(_source()) == []


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"m1": 36, "m2": 55}, "not a whole number"),  # 36 × 210 / 91
        # 50 + 40 = 90 = N: group 1 is empty
        ({"m1": 50, "m2": 40, "total": 90}, "leaves no room"),
        # m₁ = 0: e = 0, so a = 0 too; independence holds only vacuously
        ({"m1": 0, "m2": 90, "total": 100}, "a cell under 1"),
        ({"b": 71}, "stored b"),
        ({"p_answer": sympy.Rational(72, 120)}, "stored p_answer"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_table(changes, why):
    reasons = two_way_independent_cell_in_scope(_with(_source(), **changes))
    assert any(why in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_two_way_independent_cell
