"""
Prove the sine rule on a triangle drawn on the axes — ``sine_rule_proof`` (2026
May/June P2 8.1).

The generator's answers are never trusted: the triangle is rebuilt from the
figure's coordinates, its angles and side lengths measured, and the printed
statement read back and evaluated on them; each labelled side is checked against
the vertex it is measured opposite, and the memo's two expressions for the height
against the apex's height. It is wholly hand-marked, so there is no verifier
round-trip; the F1 predicate is exercised both ways.
"""

import math
import re
import types

import pytest

from content.problems.sine_rule_proof import sine_rule_proof
from content.scope.sine_rule_proof import sine_rule_proof_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(300)
_HALF = re.compile(r"\\frac\{(\\sin )?([A-Za-z])\}\{(\\sin )?([A-Za-z])\}")


def _eng():
    return Engine(registry=InMemoryRegistry({sine_rule_proof.id: sine_rule_proof}))


def _triangle(p):
    """Each vertex's angle and each named side's length, from the figure."""
    pts = {
        p["origin"]: (0.0, 0.0),
        p["axis"]: (p["base"], 0.0),
        p["apex"]: tuple(p["apex_xy"]),
    }
    angle, opposite = {}, {}
    for v, (vx, vy) in pts.items():
        (ux, uy), (wx, wy) = [q for k, q in pts.items() if k != v]
        a1 = math.atan2(uy - vy, ux - vx)
        a2 = math.atan2(wy - vy, wx - vx)
        d = abs(a1 - a2) % (2 * math.pi)
        angle[v] = min(d, 2 * math.pi - d)
        opposite[v] = math.dist((ux, uy), (wx, wy))
    return pts, angle, opposite


def _value(half, angle, side_of):
    m = _HALF.fullmatch(half)
    assert m, half
    top = math.sin(angle[m[2]]) if m[1] else side_of[m[2]]
    bottom = math.sin(angle[m[4]]) if m[3] else side_of[m[4]]
    return top / bottom


def test_every_printed_statement_holds_on_the_drawn_triangle():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(sine_rule_proof.id, seed=seed).params
        pts, angle, opposite = _triangle(p)
        side_of = {}
        for edge, label in p["side_labels"].items():
            side_of[label] = math.dist(pts[edge[0]], pts[edge[1]])
            # the side's small letter is the vertex it is measured opposite
            assert math.isclose(side_of[label], opposite[label.upper()]), seed
        lhs, rhs = p["statement_latex"].split("=")
        assert math.isclose(_value(lhs, angle, side_of), _value(rhs, angle, side_of)), (
            seed
        )
        # both base angles acute: the height's foot lies on the base
        assert max(angle[p["origin"]], angle[p["axis"]]) < math.pi / 2, seed


def test_the_memo_s_two_heights_are_the_apex_s_height():
    eng = _eng()
    for seed in range(100):
        p = eng.instantiate(sine_rule_proof.id, seed=seed).params
        pts, angle, _ = _triangle(p)
        apex, height = pts[p["apex"]], p["apex_xy"][1]
        # steps 1 and 2: h = (the side from the apex) · sin(the base angle)
        for line, v in ((p["steps"][1], p["origin"]), (p["steps"][2], p["axis"])):
            side = line.rsplit("h=", 1)[1].split("\\")[0]
            printed_hyp = {lab: e for e, lab in p["side_labels"].items()}[side]
            assert set(printed_hyp) == {p["apex"], v}, seed
            hyp = math.dist(apex, pts[v])
            assert math.isclose(hyp * math.sin(angle[v]), height), seed
        assert p["steps"][-1] == rf"\therefore\ {p['statement_latex']}", seed


def test_both_forms_and_many_letters_are_drawn():
    eng = _eng()
    ps = [eng.instantiate(sine_rule_proof.id, seed=s).params for s in _SEEDS]
    assert {p["form"] for p in ps} == {"sin_over_side", "side_over_sin"}
    assert len({p["origin"] for p in ps}) > 10


def test_a_triangle_named_k_m_n_still_gets_a_foot():
    # about one draw in 1140 takes all three of K, M, N; the foot falls to L
    eng = _eng()
    for seed in range(5000):
        p = eng.instantiate(sine_rule_proof.id, seed=seed).params
        if {p["origin"], p["axis"], p["apex"]} == set("KMN"):
            assert p["foot"] == "L", seed
            assert sine_rule_proof_in_scope(types.SimpleNamespace(params=p)) == []
            return
    pytest.fail("no K, M, N triangle in 5000 seeds")


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(sine_rule_proof.id, seed=seed)
        assert sine_rule_proof_in_scope(inst) == [], seed


def _source(**changes):
    # 2026 May/June P2 Q8.1: T at the origin, P on the x-axis, R above; RT = p,
    # RP = t; sin T / t = sin P / p (letters only)
    p = {
        "origin": "T",
        "axis": "P",
        "apex": "R",
        "foot": "K",
        "base": 5.0,
        "apex_xy": (3.0, 3.0),
        "side_labels": {"RT": "p", "RP": "t"},
        "statement_latex": r"\frac{\sin T}{t}=\frac{\sin P}{p}",
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source_and_its_reciprocal():
    assert sine_rule_proof_in_scope(_source()) == []
    flipped = r"\frac{t}{\sin T}=\frac{p}{\sin P}"
    assert sine_rule_proof_in_scope(_source(statement_latex=flipped)) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"side_labels": {"RT": "t", "RP": "p"}}, "labelled"),
        ({"statement_latex": r"\frac{\sin T}{p}=\frac{\sin P}{t}"}, "not opposite"),
        ({"statement_latex": r"\frac{\sin T}{t}=\frac{p}{\sin P}"}, "mix forms"),
        ({"apex_xy": (5.5, 3.0)}, "not over the base"),
        ({"apex": "H", "side_labels": {"HT": "p", "HP": "t"}}, "height's letter"),
    ],
    ids=["sides-swapped", "mispaired", "mixed", "obtuse-base", "letter-h"],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    assert any(match in r for r in sine_rule_proof_in_scope(_source(**change)))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_sine_rule_proof

    assert PROBLEMS[sine_rule_proof.id].template is template_sine_rule_proof


def test_the_figure_draws_the_axes_and_both_side_labels():
    from worksheets.templates.trigonometry import template_sine_rule_proof

    p = _eng().instantiate(sine_rule_proof.id, seed=3).params
    svg = template_sine_rule_proof(p).graph_svg
    for text in (p["origin"], p["axis"], p["apex"], "x", "y"):
        assert f">{text}</text>" in svg
    for label in p["side_labels"].values():
        assert f">{label}</text>" in svg
