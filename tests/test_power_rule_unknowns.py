"""
``power_rule_unknowns`` (Cambridge 0580 2025 Specimen P4 20). Numbers only.

The generator's answers are never trusted: y and dy/dx are read off the card, and
p and q are worked out from the printed coefficients by the power rule. Every
mark is round-tripped through the verifier, typed as a student types it, and the
F1 predicate is exercised both ways.
"""

import re

import pytest

from content.problems.power_rule_unknowns import power_rule_unknowns
from content.scope.power_rule_unknowns import power_rule_unknowns_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.grading import read_value
from worksheets.templates.calculus import template_power_rule_unknowns

_SEEDS = range(300)
_Y = re.compile(r"y = (\d+)x\^\{p\} \+ qx\^\{(\d+)\}")
_DY = re.compile(r"\\frac\{dy\}\{dx\} = (\d+)x\^\{p-1\} \+ (\d+)x(?:\^\{(\d+)\})?$")


def _eng():
    return Engine(
        registry=InMemoryRegistry({power_rule_unknowns.id: power_rule_unknowns})
    )


def _card(seed):
    inst = _eng().instantiate(power_rule_unknowns.id, seed=seed)
    return inst, template_power_rule_unknowns(inst.params, conv=CAMBRIDGE)


def _solve(card):
    """p and q from the printed y and dy/dx: d/dx(k x^n) = kn x^(n-1)."""
    a, m = (int(v) for v in _Y.search(card.display_math).groups())
    dp, dq, power = _DY.search(card.display_math).groups()
    assert int(power or 1) == m - 1  # the printed derivative's power is m - 1
    assert int(dp) % a == 0 and int(dq) % m == 0
    return int(dp) // a, int(dq) // m


def _rate(params, *typed):
    chain = build_verifier_chain(power_rule_unknowns.verifier_spec, params)
    steps = [SubmittedStep(read_value(t)) for t in typed]
    return chain.rate(SolutionAttempt(steps=steps))


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert _solve(card) == (inst.params["p"], inst.params["q"]), seed


def test_the_two_terms_are_always_different_powers():
    for seed in _SEEDS:
        p = _eng().instantiate(power_rule_unknowns.id, seed=seed).params
        assert p["p"] != p["m"], seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q20: coefficients 2 and 18, power 7 and
    # coefficient 21; memo 9 and 3
    params = {"a": 2, "p": 9, "m": 7, "q": 3, "dp": 18, "dq": 21}
    card = template_power_rule_unknowns(params, conv=CAMBRIDGE)
    assert _solve(card) == (9, 3)
    assert _rate(params, "9", "3").marks_awarded == 2
    assert _rate(params, "9", "7").marks_awarded == 1  # each B1 on its own
    assert _rate(params, "8", "3").marks_awarded == 1  # 18 = 2(k - 1) slip


def test_every_answer_scores_and_a_slip_does_not():
    for seed in _SEEDS:
        p = _eng().instantiate(power_rule_unknowns.id, seed=seed).params
        assert _rate(p, str(p["p"]), str(p["q"])).marks_awarded == 2, seed
        assert _rate(p, str(p["p"] - 1), str(p["q"] + 1)).marks_awarded == 0, seed


def test_the_memo_shows_the_rule_and_ticks_each_answer():
    for seed in range(40):
        inst, card = _card(seed)
        p = inst.params
        lines = card.worked_steps
        assert not isinstance(lines[0], MemoLine)
        assert r"knx^{n-1}" in lines[0]
        assert [line.engine for line in lines[1:]] == [1, 1], seed
        assert lines[1] == rf"{p['a']}p = {p['dp']} \Rightarrow p = {p['p']}"
        assert lines[2] == rf"{p['m']}q = {p['dq']} \Rightarrow q = {p['q']}"


def test_the_short_memo_keeps_the_two_ticked_lines():
    inst = _eng().instantiate(power_rule_unknowns.id, seed=1)
    full = template_power_rule_unknowns(inst.params, conv=CAMBRIDGE)
    short = template_power_rule_unknowns(inst.params, "short", conv=CAMBRIDGE)
    assert short.worked_steps == full.worked_steps[1:]


def test_a_first_power_prints_as_x():
    params = {"a": 2, "p": 9, "m": 2, "q": 3, "dp": 18, "dq": 6}
    card = template_power_rule_unknowns(params, conv=CAMBRIDGE)
    assert card.display_math.endswith("+ 6x")
    assert _solve(card) == (9, 3)


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        inst = _eng().instantiate(power_rule_unknowns.id, seed=seed)
        assert power_rule_unknowns_in_scope(inst) == [], seed


def _instance(**params):
    inst = _eng().instantiate(power_rule_unknowns.id, seed=1)
    base = {"a": 2, "p": 9, "m": 7, "q": 3, "dp": 18, "dq": 21}
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **base, **params}}
    )


@pytest.mark.parametrize(
    "params",
    [
        {"a": 1},
        {"a": 6},
        {"p": 1},
        {"p": 13},
        {"m": 1},
        {"m": 10},
        {"q": 1},
        {"q": 10},
        {"p": 7},  # p = m
        {"q": 3.0},
        {"a": True},
    ],
)
def test_the_predicate_names_a_draw_out_of_scope(params):
    assert power_rule_unknowns_in_scope(_instance(**params))


def test_the_predicate_passes_the_source_numbers():
    assert power_rule_unknowns_in_scope(_instance()) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[power_rule_unknowns.id].template is template_power_rule_unknowns
