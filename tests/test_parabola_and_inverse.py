"""
Half a parabola and its inverse, from the graph: ``parabola_and_inverse``.

The generator's answers are never trusted: P and the half drawn are read off the
printed card, a is found by trying the fractions it could be, and f⁻¹, the domains and
the ranges are checked with points of f. Marks are round-tripped through typed text, the
model is replayed, and the F1 predicate is exercised both ways.
"""

import functools
import re
import types
from fractions import Fraction

import pytest
import sympy

from content.model_catalogue import MODELS
from content.problems import parabola_and_inverse as module
from content.scope.parabola_and_inverse import parabola_and_inverse_in_scope
from problem_instantiation_tool.model import replay, same
from worksheets.generate import PROBLEMS
from worksheets.grading import grade
from worksheets.variants import _engine

ID = "parabola_and_inverse"
_SEEDS = range(1, 121)
_KEYS = ("a", "range", "f_inv", "inv_domain", "inv_range")
UP, DOWN = sympy.Interval(0, sympy.oo), sympy.Interval(-sympy.oo, 0)
x = sympy.Symbol("x")


@functools.cache
def _draws():
    insts = [(s, _engine().instantiate(ID, seed=s)) for s in _SEEDS]
    return [(s, i, PROBLEMS[ID].template(i.params)) for s, i in insts]


def _read(card):
    """P, a and whether f is drawn to the right of the y-axis, from the printed stem."""
    p = re.search(r"P\((-?\d+);\\ (-?\d+)\)", card.instruction)
    right = {r"\geq": True, r"\leq": False}[
        re.search(r"for \$x (\\\w+) 0\$", card.instruction)[1]
    ]
    px, py = int(p[1]), int(p[2])
    tried = {Fraction(n, d) for n in range(-20, 21) for d in range(1, 17)}
    (a,) = [a for a in tried if a * px * px == py]
    return px, py, a, right


def test_every_answer_fits_the_printed_half():
    for seed, inst, card in _draws():
        p, (px, _, a, right) = inst.params, _read(card)
        assert (px > 0) is right, seed
        assert p["a"] == sympy.Rational(a.numerator, a.denominator), seed
        side = 1 if right else -1
        points = [(side * k, a * k * k) for k in range(1, 6)]
        for at, value in points:
            value = sympy.Rational(value.numerator, value.denominator)
            assert p["f_inv"].subs(x, value) == at, (seed, at)
            assert value in p["range"] and value in p["inv_domain"], (seed, at)
            assert -value not in p["range"] and -value not in p["inv_domain"], seed
            assert at in p["inv_range"] and -at not in p["inv_range"], (seed, at)
        for key in ("range", "inv_domain", "inv_range"):
            assert p[key] in (UP, DOWN), (seed, key)


def test_the_marks_and_the_memo_add_up():
    for seed, _, card in _draws():
        assert [s.marks for s in card.subparts] == [2, 1, 3, 1, 1, 3, 2], seed
        for part in card.subparts:
            hand = sum(getattr(s, "hand", 0) for s in part.memo_steps)
            engine = sum(getattr(s, "engine", 0) for s in part.memo_steps)
            assert hand + engine == part.marks, (seed, part.part)
            assert engine == part.auto_marks, (seed, part.part)


def _texts(svg):
    found = re.findall(r"<text[^>]*>(.*?)</text>", svg)
    return sorted(re.sub("<[^>]*>", "", t) for t in found)


def test_the_question_draws_f_alone_and_the_memo_adds_the_inverse():
    for seed, inst, card in _draws():
        assert _texts(card.graph_svg) == sorted(["x", "y", "f", "P"]), seed
        px, py = inst.params["P"]
        more = ["x", "y", "f", "P", "f−1", "y = x"] + (["P′"] if px != py else [])
        assert _texts(card.subparts[5].memo_svg) == sorted(more), seed


def test_a_point_on_the_mirror_line_is_kept_and_named():
    own = [q for q in module.POINTS if q[0] == q[1]]
    assert own
    for q in own:
        card = PROBLEMS[ID].template(module.drawn(*q))
        assert "is on } y = x" in str(card.subparts[5].memo_steps[2]), q


def test_draws_exercise_variety():
    seen = {i.params["P"] for _, i, _ in _draws()}
    assert len(seen) > 0.75 * len(module.POINTS)
    assert {(px > 0, py > 0) for px, py in seen} == {
        (True, True),
        (True, False),
        (False, True),
        (False, False),
    }


def test_the_model_replays_and_answers_what_is_graded():
    fam = MODELS[ID]
    keys = [s["param_key"] for s in PROBLEMS[ID].problem.verifier_spec]
    for seed, inst, _ in _draws():
        m = fam.model(inst.params)
        got = replay(m, fam.ops)
        assert all(same(got[k], v) for k, v in m.results().items()), seed
        assert [n for ask in m.asks for n in ask.answers] == keys == list(_KEYS)


def _marks(seed, texts):
    steps = grade(ID, seed, [{"value": str(t)} for t in texts])["steps"]
    return [s["marks_awarded"] for s in steps]


def test_answers_as_typed_are_right_and_the_slips_are_not():
    for seed, _, card in _draws()[:25]:
        px, py, a, right = _read(card)
        up = a > 0
        sign, other = ("", "-") if right else ("-", "")
        root = f"sqrt({1 / a}*x)"
        y_side, x_side = (">=" if up else "<="), (">=" if right else "<=")
        answers = (a, f"y {y_side} 0", sign + root, f"x {y_side} 0", f"y {x_side} 0")
        assert _marks(seed, answers) == [1] * 5, (seed, answers)
        flip = {">=": "<=", "<=": ">="}
        # a with its sign lost, each set on the wrong side, the other root
        slips = (
            -a,
            f"y {flip[y_side]} 0",
            other + root,
            f"x {flip[y_side]} 0",
            f"y {flip[x_side]} 0",
        )
        assert _marks(seed, slips) == [0] * 5, (seed, slips)
        # the end left out of the range, a multiplied instead of divided
        open_end = (a, f"y {y_side[0]} 0", f"{sign}sqrt({a}*x)", *answers[3:])
        got = _marks(seed, open_end)
        assert got[1] == 0 and got[2] == (abs(a) == 1), (seed, open_end)


# ── F1 predicate (independent, both directions) ───────────────────────────────


def test_the_predicate_agrees_with_the_draw_over_the_whole_grid():
    for px in range(-5, 6):
        for py in range(-20, 21):
            half = UP if px > 0 else DOWN
            got = parabola_and_inverse_in_scope(
                types.SimpleNamespace(params={"P": (px, py), "domain": half})
            )
            assert (got == []) is ((px, py) in module.POINTS), (px, py, got)


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"P": (0, 0)}, "every a fits"),
        ({"P": (0, 3)}, "on the y-axis"),
        ({"P": (3, 0)}, "f is flat"),
        ({"P": (sympy.Rational(1, 2), 1)}, "not at whole numbers"),
        ({"domain": DOWN}, "not on the half drawn"),
        ({"domain": sympy.Interval(1, sympy.oo)}, "not one side"),
        ({"P": (3, 18)}, "off the figure"),
        ({"P": (2, 6)}, "a = 3/2"),
        ({"P": (1, 5)}, "too steep"),
    ],
)
def test_the_predicate_rejects(changes, reason):
    p = {"P": (2, 8), "domain": UP} | changes
    got = parabola_and_inverse_in_scope(types.SimpleNamespace(params=p))
    assert any(reason in r for r in got), got
