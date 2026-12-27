"""
``linear_add_pos`` on the problem model: x + a = b, one move.

The answer is worked from the equation the card prints, never from the generator's
values. Numbers only.
"""

import re

import sympy

from content.problems import linear_equation as module
from placement.probes import items_for
from problem_instantiation_tool.model import check, replay, same
from worksheets.templates.algebra import template_linear_add_pos as template
from worksheets.variants import variant

_SEEDS = range(1, 201)


def _drawn(seed):
    params = variant("linear_add_pos", seed).params
    a, b = re.fullmatch(r"x \+ (\d+) = (-?\d+)", template(params).display_math).groups()
    return int(a), int(b), module.model(params)


def test_the_model_holds_the_printed_equation_and_its_solution():
    for seed in _SEEDS:
        a, b, m = _drawn(seed)
        x = sympy.Symbol("x")
        assert m.givens == {"left": x + a, "right": b}, seed
        assert m.answers() == {"answer": b - a}, seed


def test_replaying_the_op_gives_the_stored_answer():
    for seed in _SEEDS:
        _, _, m = _drawn(seed)
        assert same(replay(m, module.OPS)["answer"], m.answers()["answer"]), seed


def test_adding_instead_of_subtracting_is_wrong():
    a, b, m = _drawn(1)
    (v,) = check(m, module.OPS, {"answer": b + a})
    assert v.status == "wrong"


def test_the_solve_is_an_item_for_solve_linear():
    items = [
        i
        for i in items_for("solve.linear", 1)
        if i.model.problem_id == "linear_add_pos"
    ]
    assert [i.asked_names() for i in items] == [("answer",)]
