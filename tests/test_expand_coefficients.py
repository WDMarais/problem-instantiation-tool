"""
The five families whose method multiplies brackets out: the brackets themselves, sent
as the expansion, are not marked right (board: expand-accepts-unexpanded.md).

The expansions are worked here from the brackets by evaluating them, not with the ops.
"""

from __future__ import annotations

import functools

import pytest
import sympy

from content.model_catalogue import MODELS
from content.steps.terms import NotAPolynomialError, coefficients, polynomial
from placement.next_lines import grade, next_lines
from placement.probes import copied
from problem_instantiation_tool.model import check
from worksheets.model_check import checked
from worksheets.variants import variant

x, t = sympy.symbols("x t")
SEEDS = range(1, 21)
PARABOLA = ("square_coeff", "x_coeff", "const")
# family -> (the ask that expands first, the move's results)
FAMILIES = {
    "parabola_from_turning_point": ("equation", PARABOLA),
    "parabola_from_graph": ("equation", PARABOLA),
    "parabola_properties": ("f_formula", PARABOLA),
    "cubic_double_root": ("coefficients", ("cube_coeff", "p", "q", "r")),
    "cubic_level_model": (
        "extreme",
        ("cube_coeff", "square_coeff", "t_coeff", "const"),
    ),
}


@functools.cache
def _model(pid, seed):
    return MODELS[pid].model(variant(pid, seed).params)


def _expansion(pid, seed):
    """The item for the family's first expansion, and the brackets it starts from."""
    model = _model(pid, seed)
    ask, names = FAMILIES[pid]
    moves = model.ask(ask).moves
    (k,) = (k for k, mv in enumerate(moves) if tuple(mv.results) == names)
    source = moves[k].inputs["f"]
    env = {**model.givens, **model.results()}
    return next_lines(model, ask, k), env[source]


@pytest.mark.parametrize("pid", FAMILIES)
def test_the_coefficients_are_the_brackets_values(pid):
    for seed in SEEDS:
        item, brackets = _expansion(pid, seed)
        (letter,) = brackets.free_symbols
        terms = list(item.expected().values())
        for v in range(-3, 3):
            total = 0
            for c in terms:  # Horner
                total = total * v + c
            assert total == brackets.subs(letter, v), (seed, v)


@pytest.mark.parametrize("pid", FAMILIES)
def test_the_unexpanded_brackets_are_not_marked_right(pid):
    ops = MODELS[pid].ops
    for seed in SEEDS:
        item, brackets = _expansion(pid, seed)
        for name in item.asked_names():
            (v,) = [v for v in grade(item, ops, {name: brackets}) if v.name == name]
            assert v.status == "wrong", (seed, name)


@pytest.mark.parametrize("pid", FAMILIES)
def test_the_check_route_takes_no_brackets_for_a_coefficient(pid):
    item, brackets = _expansion(pid, 1)
    text = str(brackets).replace("**", "^")
    reply = checked(pid, 1, dict.fromkeys(item.asked_names(), text))
    got = {v["status"] for v in reply["verdicts"] if v["name"] in item.asked_names()}
    assert got == {"unreadable"}


@pytest.mark.parametrize("pid", ("cubic_double_root", "cubic_level_model"))
def test_a_slip_in_the_expansion_is_followed_through_to_the_derivative(pid):
    name = {"cubic_double_root": "h1", "cubic_level_model": "derivative"}[pid]
    for seed in SEEDS:
        item, brackets = _expansion(pid, seed)
        (letter,) = brackets.free_symbols
        cube, square, linear, const = item.expected().values()
        slipped = (cube, -square, linear, const)
        rate = 3 * cube * letter**2 - 2 * square * letter + linear
        typed = {**dict(zip(item.asked_names(), slipped)), name: rate}
        seen = {
            (v.name, v.status)
            for v in check(_model(pid, seed), MODELS[pid].ops, typed)
            if v.name in (item.asked_names()[1], name)
        }
        want = {(item.asked_names()[1], "wrong"), (name, "follow_through")}
        # a cubic with no square term has no sign there to slip
        assert seen == want or square == 0, (seed, seen)


def test_an_expansion_already_on_the_page_is_a_copy():
    # parabola_properties prints f expanded ("show that"); the cubics' later asks
    # come after the ask that expanded
    assert copied(_expansion("parabola_properties", 1)[0])
    assert copied(next_lines(_model("cubic_double_root", 1), "inflection", 1))
    assert copied(next_lines(_model("cubic_level_model", 1), "fastest", 0))
    for pid in ("parabola_from_graph", "parabola_from_turning_point"):
        assert not any(copied(_expansion(pid, s)[0]) for s in SEEDS), pid
    assert not copied(_expansion("cubic_double_root", 1)[0])


def test_what_is_not_a_polynomial_of_that_degree_is_refused():
    for f in (1 / x, sympy.sqrt(x), x**3):
        with pytest.raises(NotAPolynomialError):
            coefficients(f, x, 2)
    assert coefficients(5, x, 2) == (0, 0, 5)
    assert polynomial((1, 0, -16), t) == t**2 - 16
