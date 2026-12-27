"""
``nonlinear_simultaneous`` on the problem model: the line put into the parabola, the
quadratic, its roots, each root's pair. Worked from the printed system.
"""

import sympy

from content.problems import nonlinear_simultaneous as fam
from placement.probes import items_for
from problem_instantiation_tool.model import check, replay, same
from tests.algebra_card import X, Y, read_equation
from worksheets.templates.algebra import template_nonlinear_simultaneous as template
from worksheets.variants import variant

PID = "nonlinear_simultaneous"
_SEEDS = range(1, 81)


def _drawn():
    for seed in _SEEDS:
        params = variant(PID, seed).params
        yield seed, params, fam.model(params)


def _read(params) -> tuple[sympy.Expr, sympy.Expr]:
    """The printed line and parabola, each as what y equals."""
    line, parabola = template(params).display_math.split(r" \quad \text{and} \quad ")
    sides = [read_equation(e) for e in (line, parabola)]
    assert all(left == Y for left, _ in sides)
    return sides[0][1], sides[1][1]


def test_the_givens_are_the_printed_system():
    for seed, params, m in _drawn():
        line, parabola = _read(params)
        assert same(m.givens["line"], line), seed
        assert same(m.givens["parabola"], parabola), seed


def test_every_move_matches_a_solve_of_the_printed_system():
    for seed, params, m in _drawn():
        line, parabola = _read(params)
        r = m.results()
        assert same(r["left"], parabola) and same(r["right"], line), seed
        assert same(r["quadratic"], parabola - line), seed
        found = sympy.solve([Y - line, Y - parabola], [X, Y], dict=True)
        assert r["x_values"] == frozenset(s[X] for s in found), seed
        assert r["solution_pairs"] == frozenset((s[X], s[Y]) for s in found), seed


def test_replay_and_the_graded_answers_agree():
    for seed, params, m in _drawn():
        got = replay(m, fam.OPS)
        assert all(same(got[n], v) for n, v in m.results().items()), seed
        for name in ("x_values", "solution_pairs"):
            assert m.answers()[name] == params[name], seed


def test_wrong_x_values_put_into_the_line_are_followed_through():
    # y = x + 1 and y = x² − x − 2: x = 3 or −1; signs slipped to −3 and 1
    m = fam.model({"m": 1, "k": 1, "p": -1, "q": -2})
    assert m.results()["x_values"] == {3, -1}
    typed = {
        "x_values": frozenset({-3, 1}),
        "solution_pairs": frozenset({(-3, -2), (1, 2)}),
    }
    got = {v.name: v.status for v in check(m, fam.OPS, typed)}
    assert got["x_values"] == "wrong"
    assert got["solution_pairs"] == "follow_through"


def test_each_node_gives_an_item():
    for node, asked in (
        ("substitute.eliminate", ("left", "right")),
        ("rearrange.standard_form.quadratic", ("quadratic",)),
        ("substitute.back", ("solution_pairs",)),
    ):
        items = [i for i in items_for(node, 1) if i.model.problem_id == PID]
        assert [i.asked_names() for i in items] == [asked], node
