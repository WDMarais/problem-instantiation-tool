"""
Calculus, optimisation — ``poster_margins`` (2023 Nov P1 9): a printed rectangle
inside page margins; show the page's area as a function of x, then minimise it.

The generator's answers are never trusted. The area and the margins are read off the
card's stem, and which way AD runs off the figure (where A and D sit). The page's
sides are built from those directly, the printed A(x) must equal their product, and
the least area is found by SymPy's own derivative, checked against its neighbours,
and to one decimal place in decimals. Every
mark is round-tripped through the verifier, and the F1 predicate is exercised both
ways. Numbers only.
"""

import re
import types
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal, getcontext

import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)

from content.problems import poster_margins as module
from content.problems.poster_margins import poster_margins
from content.scope.poster_margins import poster_margins_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.calculus import template_poster_margins as template

_x = sympy.Symbol("x")
getcontext().prec = 40
_STEM = (
    r"area of \$ABCD\$ is \$(\d+)\$ cm.*\$(\d+)\$ cm from the left and right"
    r".*\$(\d+)\$ cm from the top and bottom"
)


def _all(n=200):
    eng = Engine(registry=InMemoryRegistry({poster_margins.id: poster_margins}))
    return [(s, eng.instantiate(poster_margins.id, seed=s)) for s in range(n)]


def _letter_at(svg, letter):
    m = re.search(rf'<text x="([\d.]+)" y="([\d.]+)"[^>]*>{letter}</text>', svg)
    return float(m.group(1)), float(m.group(2))


def _read(card):
    """(P, left/right margin, top/bottom margin, AD across?) off the card."""
    area, lr, tb = map(int, re.search(_STEM, card.instruction).groups())
    (ax, ay), (dx, dy) = (
        _letter_at(card.graph_svg, "A"),
        _letter_at(card.graph_svg, "D"),
    )
    assert ax == dx or ay == dy
    return area, lr, tb, ay == dy


def _printed_area(card):
    """A(x) from 9.1's instruction: "A(x) = \\dfrac{3456}{x} + 6x + 480"."""
    text = re.search(r"A\(x\) = (.*)\$", card.subparts[0].instruction).group(1)
    text = re.sub(r"\\dfrac\{(\d+)\}\{x\}", r"(\1)/x", text)
    return parse_expr(
        text, {"x": _x}, standard_transformations + (implicit_multiplication,)
    )


def _page(card):
    area, lr, tb, across = _read(card)
    width, height = (_x, area / _x) if across else (area / _x, _x)
    return (width + 2 * lr) * (height + 2 * tb)


def test_the_printed_area_is_the_pages():
    for seed, inst in _all():
        card = template(inst.params)
        assert sympy.simplify(_printed_area(card) - _page(card)) == 0, seed


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        page = _page(template(p))
        f = sympy.lambdify(_x, page)
        d = sympy.diff(page, _x)
        (best,) = [r for r in sympy.solve(d, _x) if r.is_positive]
        assert sympy.simplify(p["best_x"] - best) == 0, seed
        # the least area: a millimetre either side is more
        b = float(best)
        assert f(b) < f(b - 0.1) and f(b) < f(b + 0.1), seed
        assert sympy.simplify(p["other"] * _x - _read(template(p))[0]) == 0, seed
        assert sympy.simplify(p["derivative"] - d) == 0, seed


def _one_place(card) -> str:
    """x to one decimal place, from the stem in decimals: √(hP/v), half up."""
    area, lr, tb, across = _read(card)
    h, v = (lr, tb) if across else (tb, lr)
    x = (Decimal(h * area) / v).sqrt()
    if x == x.to_integral_value():
        return str(int(x))
    return str(x.quantize(Decimal("0.1"), ROUND_HALF_UP)).replace(".", "{,}")


def test_the_memo_gives_x_to_one_place_when_it_is_not_whole():
    for seed, inst in _all():
        card = template(inst.params)
        minimise = card.subparts[1]
        want = _one_place(card)
        assert minimise.memo_steps[-1].endswith(rf"{want} \quad (x > 0)"), seed
        # asked every time, whole or not: its absence would give a whole x away
        assert "correct to one decimal place" in minimise.instruction, seed


def _results(**d):
    blank = ProblemModel("poster_margins", d, module._asks(defaultdict(lambda: None)))
    return {**d, **replay(blank, module.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P1 Q9: 432 cm², AD = x across, 4 cm left and right, 3 cm top and bottom
    drawn = {"area": 432, "a": 4, "b": 3, "direction": "across"}
    p = drawn | _results(**module._givens(drawn))
    assert p["other"] == 432 / _x
    assert p["page_area"] == 3456 / _x + 6 * _x + 480
    assert p["derivative"] == 6 - 3456 / _x**2
    assert p["best_x"] == 24
    card = template(p)
    assert card.subparts[0].instruction.endswith(
        r"$A(x) = \dfrac{3456}{x} + 6x + 480$."
    )
    assert card.subparts[1].memo_steps[-1] == r"x = 24 \quad (x > 0)"


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["direction"] for p in ps} == {"across", "down"}
    assert {p["a"] for p in ps} == {p["b"] for p in ps} == set(module.MARGINS)
    assert any(p["a"] == p["b"] for p in ps) and any(p["a"] != p["b"] for p in ps)
    xs = {p["best_x"] for p in ps}
    assert min(xs) < 10 and max(xs) > 30
    # whole and not whole, about half each
    whole = sum(p["best_x"].is_Integer for p in ps)
    assert 150 < whole < 250
    # x² a fraction (hP/v) as well as a whole non-square
    assert any(not (p["best_x"] ** 2).is_Integer for p in ps)
    assert any((p["best_x"] ** 2).is_Integer and not p["best_x"].is_Integer for p in ps)
    # the other side P/x is not always a whole number
    assert any(p["area"] % p["best_x"] for p in ps)


_KEYS = ("other", "derivative", "best_x")


def _rate(inst, **over):
    vals = {k: inst.params[k] for k in _KEYS} | over
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[k]) for k in _KEYS])
    )


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(40):
        p = inst.params
        full = _rate(inst)
        assert full.marks_awarded == 3 == full.marks_possible, seed
        # the other side as area times x
        assert _rate(inst, other=p["area"] * _x).marks_awarded == 2, seed
        # x⁻¹ differentiated as x⁻¹ (the power left alone)
        c = p["derivative"].coeff(_x, -2)
        slip = p["derivative"] - c / _x**2 + c / _x
        assert _rate(inst, derivative=slip).marks_awarded == 2, seed
        # x² for x: the root not taken
        assert _rate(inst, best_x=p["best_x"] ** 2).marks_awarded == 2, seed
        # x to one decimal place gets the mark; a tenth off does not
        one = round(float(p["best_x"]), 1)
        assert _rate(inst, best_x=one).marks_awarded == 3, seed
        assert _rate(inst, best_x=one + 0.1).marks_awarded == 2, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert poster_margins_in_scope(inst) == [], seed


def _fake(**over):
    g = {"area": 432, "a": 4, "b": 3, "direction": "across"}
    return types.SimpleNamespace(params=g | over)


def test_predicate_accepts_the_source_and_its_turn():
    assert poster_margins_in_scope(_fake()) == []
    # AD down: h = 3, v = 4, x = √(3·432/4) = 18
    assert poster_margins_in_scope(_fake(direction="down")) == []


def test_predicate_accepts_a_least_area_off_a_whole_cm():
    # √(4·400/3) = 23,09…: asked to one decimal place
    assert poster_margins_in_scope(_fake(area=400)) == []


def test_predicate_rejects_bad_numbers_and_directions():
    assert poster_margins_in_scope(_fake(a=0))
    assert poster_margins_in_scope(_fake(area=-432))
    assert poster_margins_in_scope(_fake(direction="diagonal"))


def test_the_card_shows_the_method():
    from worksheets.generate import PROBLEMS

    for _, inst in _all(40):
        card = template(inst.params)
        assert [sp.suffix for sp in card.subparts] == ["1", "2"]
        show, minimise = (sp.memo_steps for sp in card.subparts)
        # the other side, the product, expanded, collected
        assert len(show) == 4 and show[0].startswith(r"x \cdot AB = ")
        # A as powers, A′ = 0, x², x
        assert len(minimise) == 4 and r"A'(x) = " in minimise[1]
        assert card.graph_svg.startswith("<svg")
    assert PROBLEMS[poster_margins.id].template is template
