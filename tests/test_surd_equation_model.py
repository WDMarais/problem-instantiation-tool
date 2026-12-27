"""
``surd_equation`` on the problem model: the surd isolated, both sides squared, the
quadratic, its roots, the check. Worked from the printed equation, not the generator.
"""

import sympy

from content.problems import surd_equation as fam
from placement.probes import items_for
from problem_instantiation_tool.model import check, replay, same
from tests.algebra_card import X, read_equation
from worksheets.templates.algebra import template_surd_equation as template
from worksheets.variants import variant

PID = "surd_equation"
_SEEDS = range(1, 81)


def _drawn():
    for seed in _SEEDS:
        params = variant(PID, seed).params
        yield seed, params, fam.model(params)


def test_the_givens_are_the_printed_equation_with_the_surd_not_alone():
    for seed, params, m in _drawn():
        left, right = read_equation(template(params, display="rearrange").display_math)
        g = m.givens
        assert same(left, sympy.sqrt(g["radicand"]) + g["moved"]), seed
        assert same(right, g["total"]), seed


def test_isolating_gives_the_standard_display():
    for seed, params, m in _drawn():
        left, right = read_equation(template(params).display_math)
        assert same(left, sympy.sqrt(m.givens["radicand"])), seed
        assert same(right, m.results()["side"]), seed


def test_the_roots_come_from_squaring_what_is_printed():
    for seed, params, m in _drawn():
        left, right = read_equation(template(params).display_math)
        r = m.results()
        assert same(r["squared_left"], left**2), seed
        assert same(r["squared_right"], right**2), seed
        squared = sympy.expand(right**2 - left**2)
        assert same(r["quadratic"], squared), seed  # x² leads, coefficient 1
        assert r["candidate_roots"] == frozenset(sympy.solve(squared, X)), seed
        # valid: true in the equation as printed
        kept = {t for t in r["candidate_roots"] if (left - right).subs(X, t) == 0}
        assert r["valid_roots"] == kept, seed


def test_replay_and_the_graded_answers_agree():
    sizes = set()
    for seed, params, m in _drawn():
        got = replay(m, fam.OPS)
        assert all(same(got[n], v) for n, v in m.results().items()), seed
        for name in ("candidate_roots", "valid_roots"):
            assert m.answers()[name] == params[name], seed
        sizes.add(len(params["valid_roots"]))
    assert sizes == {1, 2}


def test_keeping_a_false_root_is_wrong_and_a_slip_is_followed():
    # √(−x − 5) − x = 5: x = −6 or −5, and −6 gives √1 ≠ −1
    m = fam.model({"a": -1, "b": -5, "c": 5, "s": 1})
    assert m.results()["valid_roots"] == {-5}
    kept = {"valid_roots": frozenset({-6, -5})}
    assert check(m, fam.OPS, kept)[-1].status == "wrong"
    # the constant of the quadratic slipped to 28: x = −7 or −4, neither valid
    typed = {
        "quadratic": X**2 + 11 * X + 28,
        "candidate_roots": frozenset({-7, -4}),
        "valid_roots": frozenset(),
    }
    got = {v.name: v.status for v in check(m, fam.OPS, typed)}
    assert got["quadratic"] == "wrong"
    assert got["candidate_roots"] == got["valid_roots"] == "follow_through"


def test_each_surd_node_gives_an_item():
    for node, asked in (
        ("rearrange.isolate_radical", ("side",)),
        ("rearrange.square_both_sides", ("squared_left", "squared_right")),
        ("rearrange.standard_form.quadratic", ("quadratic",)),
        ("select.reject_extraneous", ("valid_roots",)),
    ):
        items = [i for i in items_for(node, 1) if i.model.problem_id == PID]
        assert [i.asked_names() for i in items] == [asked], node
