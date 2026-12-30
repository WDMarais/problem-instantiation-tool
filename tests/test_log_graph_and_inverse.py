"""
A log graph, its inverse and a triangle: ``log_graph_and_inverse`` (2024 May/June P1
Q5, 2021 Nov P1 6.2).

The generator's answers are never trusted: P and the inequality are read off the
printed card and every answer is worked out from them another way (a by trying whole
numbers, the x-values by testing points, the area by coordinates). Marks are
round-tripped through typed text, the model is replayed, and the F1 predicate is
exercised both ways. Numbers only.
"""

import functools
import re
import types
from fractions import Fraction

import pytest
import sympy

from content.model_catalogue import MODELS
from content.problems import log_graph_and_inverse as module
from content.scope.log_graph_and_inverse import log_graph_and_inverse_in_scope
from problem_instantiation_tool.model import replay, same
from worksheets.generate import PROBLEMS
from worksheets.grading import grade
from worksheets.variants import _engine

ID = "log_graph_and_inverse"
_SEEDS = range(1, 121)
_KEYS = ("image_x", "image_y", "a", "f_inv", "xs", "area")
x = sympy.Symbol("x")


@functools.cache
def _draws():
    insts = [(s, _engine().instantiate(ID, seed=s)) for s in _SEEDS]
    return [(s, i, PROBLEMS[ID].template(i.params)) for s, i in insts]


def _read(card):
    """P, and the inequality as (low, sign, sign, high)."""
    p = re.search(r"P\((\d+);\\ (\d+)\)", card.instruction)
    ask = re.search(
        r"\$(-\d) (<|\\leq) f\(x\) (<|\\leq) (\d)\$", card.subparts[3].instruction
    )
    return (int(p[1]), int(p[2])), (int(ask[1]), ask[2], ask[3], int(ask[4]))


def _base(point) -> int:
    (a,) = [a for a in range(2, 40) if a ** point[1] == point[0]]
    return a


def test_every_answer_matches_an_independent_solve():
    for seed, inst, card in _draws():
        p, (point, _) = inst.params, _read(card)
        a = _base(point)
        assert (p["image_x"], p["image_y"]) == (point[1], point[0]), seed
        assert p["a"] == a and p["f_inv"] == a**x, seed
        (x1, y1), (x2, y2), (x3, y3) = (0, 1), (a, 1), (point[1], point[0])
        twice = abs(x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
        assert p["area"] == sympy.Rational(twice, 2), seed


def test_the_x_values_are_those_that_make_the_printed_inequality_true():
    for seed, inst, card in _draws():
        point, (low, s1, s2, high) = _read(card)
        a, xs = Fraction(_base(point)), inst.params["xs"]
        # f(a^c) = c: whole c on either side of each end, and the ends themselves
        for c in range(low - 2, high + 3):
            wanted = (low < c or (low == c and s1 == r"\leq")) and (
                c < high or (c == high and s2 == r"\leq")
            )
            assert bool(xs.contains(sympy.Rational(str(a**c)))) is wanted, (seed, c)


def test_the_source_paper():
    p = module.source_params()
    assert [p[k] for k in _KEYS if k != "xs"] == [2, 4, 2, 2**x, 3]
    assert p["xs"] == sympy.Interval(sympy.Rational(1, 2), 4)
    card = PROBLEMS[ID].template(p)
    assert [s.marks for s in card.subparts] == [2, 2, 2, 2, 4]


def test_the_memo_adds_up_to_the_marks_of_each_part():
    for seed, _, card in _draws():
        for part in card.subparts:
            hand = sum(getattr(s, "hand", 0) for s in part.memo_steps)
            engine = sum(getattr(s, "engine", 0) for s in part.memo_steps)
            assert hand + engine == part.marks, (seed, part.part)
            assert engine == part.auto_marks, (seed, part.part)


def test_the_figure_does_not_print_the_answers():
    want = sorted(["x", "y", "y = x", "f", "f−1", "P", "P′", "R", "T"])
    for seed, _, card in _draws():
        texts = re.findall(r"<text[^>]*>(.*?)</text>", card.graph_svg)
        assert sorted(re.sub("<[^>]*>", "", t) for t in texts) == want, seed


def test_draws_exercise_variety():
    ps = [i.params for _, i, _ in _draws()]
    assert {(p["a"], p["image_x"]) for p in ps} == set(module.POINTS)
    asked = [p["between"] for p in ps]
    assert {b.inf for b in asked} == set(module.LOW)
    assert {b.sup for b in asked} == set(module.HIGH)
    assert len({(b.left_open, b.right_open) for b in asked}) == 4


def test_the_model_replays_and_answers_what_is_graded():
    fam = MODELS[ID]
    keys = [s["param_key"] for s in PROBLEMS[ID].problem.verifier_spec]
    for seed, inst, _ in _draws():
        m = fam.model(inst.params)
        got = replay(m, fam.ops)
        assert all(same(got[k], v) for k, v in m.results().items()), seed
        assert [n for a in m.asks for n in a.answers] == keys == list(_KEYS)


def _marks(seed, texts):
    steps = grade(ID, seed, [{"value": str(t)} for t in texts])["steps"]
    return [s["marks_awarded"] for s in steps]


def test_answers_as_typed_are_right_and_the_slips_are_not():
    for seed, _, card in _draws()[:25]:
        (px, py), (low, s1, s2, high) = _read(card)
        a = _base((px, py))
        s1, s2 = (s.replace(r"\leq", "<=") for s in (s1, s2))
        area = Fraction(a * (px - 1), 2)
        right = (py, px, a, f"{a}^x", f"1/{a**-low} {s1} x {s2} {a**high}", area)
        assert _marks(seed, right) == [1] * 6, (seed, right)
        # P itself, P's x over its y for a, x^a, f's values for x's, height P's own y
        slips = (px, py, a + 1, f"x^{a}", f"{low} {s1} x {s2} {high}", area * 2)
        assert _marks(seed, slips) == [0] * 6, (seed, slips)
        flipped = {"<": "<=", "<=": "<"}
        ends = f"1/{a**-low} {flipped[s1]} x {s2} {a**high}"
        assert _marks(seed, (*right[:4], ends, area))[4] == 0, (seed, ends)


# ── F1 predicate (independent, both directions) ───────────────────────────────


def test_every_draw_is_in_scope():
    for seed, inst, _ in _draws():
        assert log_graph_and_inverse_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"P": (-4, 2)}, "no log of"),
        ({"P": (1, 0)}, "every base"),
        ({"P": (1, 2)}, "log 1 is not"),
        ({"P": (sympy.Rational(1, 4), 2)}, "not at whole numbers"),
        ({"P": (4, -2)}, "a base under 1"),
        ({"P": (5, 1)}, "P is T"),
        ({"P": (10, 2)}, "no whole a"),
        ({"P": (32, 5)}, "is past"),
        ({"between": sympy.Interval(sympy.Rational(-1, 2), 2)}, "not both whole"),
    ],
)
def test_the_predicate_rejects(changes, reason):
    p = {"P": (4, 2), "between": sympy.Interval(-1, 2)} | changes
    got = log_graph_and_inverse_in_scope(types.SimpleNamespace(params=p))
    assert any(reason in r for r in got), got
