"""
``lines_region_draw`` (Cambridge 0580 2025 Specimen P4 8).

The generator's answers are never trusted: the lines and the three inequalities
are read back from what the card prints, and R's corners are recomputed by
intersecting every pair of boundary lines (the two lines, the axes, the grid's
far edges) and keeping the points that satisfy everything. Nothing is graded by
the engine (both parts are drawings), so the marks are checked as hand marks, and
the F1 predicate is exercised both ways.
"""

import itertools
import re

import sympy

from content.problems.lines_region_draw import (
    EmptyRegionError,
    corners,
    lines_region_draw,
)
from content.scope.lines_region_draw import lines_region_draw_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import ProblemInstance
from worksheets.conventions import CAMBRIDGE, NSC
from worksheets.templates.functions import template_lines_region_draw

_SEEDS = range(200)
X, Y = sympy.symbols("x y")


def _eng():
    return Engine(registry=InMemoryRegistry({lines_region_draw.id: lines_region_draw}))


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(lines_region_draw.id, seed=seed)
    return inst, template_lines_region_draw(inst.params, conv=conv)


def _relation(tex):
    """'y \\leqslant 2x' → the sympy relation it prints."""
    tex = tex.replace(r"\leqslant", "<=").replace(r"\geqslant", ">=")
    tex = re.sub(r"(\d)x", r"\1*x", tex)
    lhs, op, rhs = re.match(r"(.+?)\s*(<=|>=)\s*(.+)", tex).groups()
    lhs, rhs = sympy.sympify(lhs), sympy.sympify(rhs)
    return lhs <= rhs if op == "<=" else lhs >= rhs


def _printed(card):
    """The two lines (as expressions equal to 0) and three relations the card
    prints."""
    lines_part, region_part = card.subparts
    eqs = re.findall(r"\$([^$]+)\$", lines_part.instruction)
    lines = []
    for e in eqs:
        lhs, rhs = e.split("=")
        lines.append(
            sympy.sympify(re.sub(r"(\d)x", r"\1*x", lhs))
            - sympy.sympify(re.sub(r"(\d)x", r"\1*x", rhs))
        )
    texts = re.findall(r"\$([^$]+)\$", region_part.instruction)
    return lines, [_relation(t) for t in texts if "slant" in t]


def _solve(card):
    """R's corners on the 0 to 8 grid, from the printed lines and inequalities."""
    lines, rels = _printed(card)
    bounds = [*lines, X, Y, X - 8, Y - 8]
    grid = [X >= 0, Y >= 0, X <= 8, Y <= 8]
    found = set()
    for a, b in itertools.combinations(bounds, 2):
        sol = sympy.solve([a, b], [X, Y], dict=True)
        if len(sol) != 1:
            continue
        pt = (sol[0][X], sol[0][Y])
        if all(bool(r.subs({X: pt[0], Y: pt[1]})) for r in [*rels, *grid]):
            found.add(pt)
    return found


def test_the_card_prints_two_lines_and_three_inequalities():
    for seed in range(40):
        _, card = _card(seed)
        lines, rels = _printed(card)
        assert len(lines) == 2, seed
        assert len(rels) == 3, seed


def test_every_corner_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert _solve(card) == set(inst.params["corners"]), seed


def test_the_memo_prints_every_corner_and_both_lines_points():
    for seed in range(40):
        inst, card = _card(seed)
        lines_memo = " ".join(card.subparts[0].memo_steps)
        region_memo = " ".join(card.subparts[1].memo_steps)
        c = inst.params["c"]
        assert f"(0, {c})" in lines_memo and f"({c}, 0)" in lines_memo, seed
        k, mk = inst.params["through"]
        assert f"({k}, {mk})" in lines_memo, seed
        for x, y in inst.params["corners"]:
            assert CAMBRIDGE.pt(x, y) in region_memo, seed


def test_the_source_numbers_reproduce_its_region():
    # Cambridge 0580 2025 Specimen P4 Q8: y = x, x + y = 7; y ≥ 0, y ≤ x,
    # x + y ≥ 7 (numbers only)
    h = sympy.Rational(7, 2)
    assert set(corners(1, 7, below=True, beyond=True)) == {
        (7, 0),
        (8, 0),
        (8, 8),
        (h, h),
    }


def test_both_sides_of_both_lines_are_drawn():
    seen = set()
    for seed in _SEEDS:
        p = _eng().instantiate(lines_region_draw.id, seed=seed).params
        seen.add((p["below"], p["beyond"]))
    assert seen == {(True, True), (True, False), (False, True), (False, False)}


def test_the_grid_is_blank_on_the_card_and_drawn_in_the_memo():
    _, card = _card(0)
    assert "<svg" in card.graph_svg
    assert "<polyline" not in card.graph_svg and "<polygon" not in card.graph_svg
    lines_svg, region_svg = (s.memo_svg for s in card.subparts)
    assert lines_svg.count("<polyline") == 2 and "<polygon" not in lines_svg
    assert "<polygon" in region_svg


def test_the_conventions_print_the_signs_and_points():
    _, nsc = _card(3, conv=NSC)
    _, cam = _card(3, conv=CAMBRIDGE)
    assert r"\le" in nsc.instruction and r"\leqslant" not in nsc.instruction
    assert r"\leqslant" in cam.instruction
    assert ";" in nsc.subparts[0].memo_steps[0]
    assert ", " in cam.subparts[0].memo_steps[0]


def test_every_mark_is_a_hand_mark():
    _, card = _card(0)
    assert [(s.marks, s.auto_marks) for s in card.subparts] == [(3, 0), (1, 0)]
    assert lines_region_draw.verifier_spec == []


def test_an_empty_region_raises():
    # never drawn (every draw has area), but the guard must hold if ranges move
    try:
        corners(1, 30, below=True, beyond=True)
    except EmptyRegionError:
        return
    raise AssertionError("an empty region should raise")


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(lines_region_draw.id, seed=seed)
        assert lines_region_draw_in_scope(inst) == [], seed


def test_the_predicate_rejects_what_it_should():
    inst = _eng().instantiate(lines_region_draw.id, seed=0)
    bad = dict(inst.params, m=5, c=9, through=(1, 3))
    reasons = lines_region_draw_in_scope(_with(inst, bad))
    assert any("gradient 5" in r for r in reasons)
    assert any("x + y = 9" in r for r in reasons)
    assert any("not a grid point" in r for r in reasons)
    # below y = x, above the x-axis and towards the origin of x + y = 0: empty
    bad = dict(inst.params, m=1, c=0, below=True, beyond=False, through=(8, 8))
    reasons = lines_region_draw_in_scope(_with(inst, bad))
    assert any("no point of the grid" in r for r in reasons)


def _with(inst, params):
    return ProblemInstance.model_validate({**inst.model_dump(), "params": params})


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[lines_region_draw.id].template is template_lines_region_draw
