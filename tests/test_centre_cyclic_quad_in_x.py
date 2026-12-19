"""
Circle geometry — ``centre_cyclic_quad_in_x`` (2023 November P2 8.2), numbers only.

The generator's answers are never trusted: the value is solved from the two
expressions the card prints (half of Ô₁ plus Ĉ is 180°), and the figure is checked
from the drawn points: the angles at O, A and C measured there are the printed
expressions at that value. The engine mark is round-tripped through the verifier,
and the F1 predicate is exercised both ways.
"""

import math
import re
import types
from fractions import Fraction

import pytest

from content.problems.centre_cyclic_quad_in_x import centre_cyclic_quad_in_x
from content.scope.centre_cyclic_quad_in_x import centre_cyclic_quad_in_x_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(300)


def _eng():
    return Engine(
        registry=InMemoryRegistry({centre_cyclic_quad_in_x.id: centre_cyclic_quad_in_x})
    )


def _card(params):
    from worksheets.templates.euclidean_geometry import template_centre_cyclic_quad_in_x

    return template_centre_cyclic_quad_in_x(params)


def _linear(text: str, var: str) -> tuple[int, int]:
    """(coefficient, constant) of a printed ``4x + 100^\\circ``, ``x - 12^\\circ``
    or ``2x``."""
    m = re.fullmatch(rf"(\d*){var}(?: ([+-]) (\d+)\^\\circ)?", text)
    assert m, text
    coef = int(m[1]) if m[1] else 1
    const = 0 if m[2] is None else int(m[3]) * (1 if m[2] == "+" else -1)
    return coef, const


def _givens(p):
    card, lab, v = _card(p), p["labels"], p["var"]
    centre = re.search(r"\\hat\{O\}_1 = (.+?)\$", card.instruction)[1]
    at_c = re.search(rf"\\hat\{{{lab['C']}\}} = (.+?)\$", card.instruction)[1]
    return _linear(centre, v), _linear(at_c, v)


def _solve(p):
    """½Ô₁ + Ĉ = 180° (∠ at centre, then opposite angles of the cyclic quad)."""
    (cp, cq), (cr, cs) = _givens(p)
    return (180 - Fraction(cq, 2) - cs) / (Fraction(cp, 2) + cr)


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(centre_cyclic_quad_in_x.id, seed=seed).params
        assert _solve(p) == p["answer"], seed


def _angle(pt, v, a, b):
    (vx, vy), (ax, ay), (bx, by) = pt[v], pt[a], pt[b]
    u = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
    return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))


def test_the_figure_is_what_the_card_states():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(centre_cyclic_quad_in_x.id, seed=seed).params
        pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
        x = _solve(p)
        (cp, cq), (cr, cs) = _givens(p)
        for k in "ABCD":
            assert math.isclose(math.dist(pt["O"], pt[k]), 1), seed
        assert math.isclose(_angle(pt, "A", "B", "D"), (cp * x + cq) / 2), seed
        assert math.isclose(_angle(pt, "C", "B", "D"), cr * x + cs), seed
        # Ô₁ on C's side: A and C are on opposite sides of BD, and the minor BOD
        # is Ô₁ exactly when it is under 180°.
        minor = _angle(pt, "O", "B", "D")
        want = cp * x + cq
        assert math.isclose(minor if want <= 180 else 360 - minor, want), seed


def _balanced(tex: str) -> bool:
    depth = 0
    for ch in tex:
        depth += {"{": 1, "}": -1}.get(ch, 0)
        if depth < 0:
            return False
    return depth == 0


def test_the_memo_works_from_the_printed_numbers():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(centre_cyclic_quad_in_x.id, seed=seed).params
        card, lab = _card(p), p["labels"]
        steps = card.worked_steps
        assert "at centre" in steps[0] and "circumference" in steps[0]
        assert "cyclic quad" in steps[1]
        assert steps[-1] == f"{p['var']} = {_solve(p)}^\\circ", seed
        for tex in [card.instruction, *steps]:
            assert _balanced(tex), (seed, tex)
        assert card.instruction.count(f"O{lab['B']}") == 1, seed
        assert "<svg" in card.graph_svg


def _source_params():
    # 2023 November P2 Q8.2: Ô₁ = 4x + 100°, Ĉ = x + 34°, so x = 32° (numbers
    # only). The drawn Â is then 114°, and Ô₁ = 228° is reflex.
    alpha = 114
    pos = {"B": 0.0, "C": alpha, "D": 2.0 * alpha, "A": 2 * alpha + 66}
    pts = {"O": (0.0, 0.0)}
    for k, d in pos.items():
        pts[k] = (math.cos(math.radians(d)), math.sin(math.radians(d)))
    return {
        "var": "x",
        "x": 32,
        "alpha": alpha,
        "p": 4,
        "q": 100,
        "r": 1,
        "s": 34,
        "labels": {"A": "A", "B": "B", "C": "C", "D": "D"},
        "pts": pts,
        "pose": {"rotate_deg": 0.0, "scale": 1.0, "reflect": False},
        "answer": 32,
    }


def test_the_source_numbers_reproduce_its_answers():
    p = _source_params()
    card = _card(p)
    assert r"\hat{O}_1 = 4x + 100^\circ" in card.instruction
    assert r"\hat{C} = x + 34^\circ" in card.instruction
    assert "ABCD" in card.instruction
    assert _solve(p) == 32
    assert card.worked_steps[0].count("2x + 50^\\circ") == 1
    assert card.worked_steps[3] == "3x = 96^\\circ"


def test_the_draw_varies():
    eng = _eng()
    ps = [eng.instantiate(centre_cyclic_quad_in_x.id, seed=s).params for s in _SEEDS]
    assert {p["p"] for p in ps} == {2, 4, 6}
    assert {p["r"] for p in ps} == {1, 2, 3}
    assert {p["var"] for p in ps} == {"x", "y"}
    assert any(p["p"] * p["x"] + p["q"] > 180 for p in ps)  # reflex Ô₁
    assert any(p["p"] * p["x"] + p["q"] < 180 for p in ps)
    assert any(p["s"] < 0 for p in ps) and any(p["q"] < 0 for p in ps)
    assert len({p["x"] for p in ps}) == 31
    # which letter carries Ĉ varies, with the quadrilateral still named in order
    assert len({p["labels"]["C"] for p in ps if "A" in p["labels"].values()}) == 4


def test_the_quadrilateral_is_named_round_the_circle():
    from worksheets.templates.euclidean_geometry import _quad_name

    assert _quad_name({"A": "C", "B": "D", "C": "A", "D": "B"}) == "ABCD"
    assert _quad_name({"A": "A", "B": "D", "C": "C", "D": "B"}) == "ABCD"
    assert _quad_name({"A": "R", "B": "S", "C": "P", "D": "Q"}) == "PQRS"


def test_the_reflex_angle_is_drawn_on_c_side():
    from worksheets.templates.euclidean_geometry import _centre_cyclic_quad_scene

    p = _source_params()
    svg = _centre_cyclic_quad_scene(p)
    arcs = [m for m in re.findall(r'<polyline points="([^"]+)"', svg)]
    # the reflex arc is sampled with more points than a minor one would be
    assert any(len(a.split()) > 15 for a in arcs)


# ── grading ──────────────────────────────────────────────────────────────────────


def test_the_value_is_engine_graded():
    inst = _eng().instantiate(centre_cyclic_quad_in_x.id, seed=7)
    want = int(inst.params["answer"])
    right = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(str(want))]))
    assert (right.marks_awarded, right.marks_possible) == (1, 1)
    wrong = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(str(want + 1))]))
    assert wrong.marks_awarded == 0


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(centre_cyclic_quad_in_x.id, seed=seed)
        assert centre_cyclic_quad_in_x_in_scope(inst) == [], seed


def _source(**changes):
    p = _source_params()
    pts = changes.pop("pts", {})
    p["pts"] = {**p["pts"], **pts}
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert centre_cyclic_quad_in_x_in_scope(_source()) == []


def _at(deg):
    return (math.cos(math.radians(deg)), math.sin(math.radians(deg)))


@pytest.mark.parametrize(
    "change, match",
    [
        ({"answer": 31}, "not the solved"),
        ({"s": 35}, "not one positive whole value"),
        ({"q": 98, "s": 35}, "the drawn"),
        ({"p": 3}, "not as printed"),
        ({"r": 1.5}, "not whole numbers"),
        ({"var": "t"}, "not a named one"),
        ({"labels": {"A": "A", "B": "O", "C": "C", "D": "D"}}, "vertex letters"),
        ({"pts": {"C": (0.9, 0.9)}}, "not on the circle"),
        ({"pts": {"A": _at(150)}}, "not in the order"),
        ({"pts": {"C": _at(220)}}, "arc apart"),
    ],
    ids=[
        "wrong-answer",
        "not-whole",
        "not-drawn",
        "odd-centre-coefficient",
        "not-whole-coefficient",
        "bad-letter",
        "o-as-vertex",
        "off-circle",
        "out-of-order",
        "crowded",
    ],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = centre_cyclic_quad_in_x_in_scope(_source(**change))
    assert any(match in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import template_centre_cyclic_quad_in_x

    assert (
        PROBLEMS[centre_cyclic_quad_in_x.id].template
        is template_centre_cyclic_quad_in_x
    )
