"""
A line, its inverse and the triangle they make: ``line_and_inverse`` (2022 Nov P1 Q5).

The generator's answers are never trusted: m and c are read off the printed g(x), and
every answer is worked out from them another way (g⁻¹ by undoing g, A by equating the
two lines, the area by coordinates). Marks are round-tripped through typed text, the
model is replayed, and the F1 predicate is exercised both ways. Numbers only.
"""

import functools
import re
import types

import pytest
import sympy

from content.model_catalogue import MODELS
from content.problems import line_and_inverse as module
from content.scope.line_and_inverse import line_and_inverse_in_scope
from problem_instantiation_tool.model import replay, same
from worksheets.generate import PROBLEMS
from worksheets.grading import grade
from worksheets.variants import _engine

ID = "line_and_inverse"
_SEEDS = range(1, 151)
R = sympy.Rational
x = sympy.Symbol("x")
_KEYS = ("b_y", "g_inv", "a_x", "a_y", "ab", "area")


@functools.cache
def _draws():
    insts = [(s, _engine().instantiate(ID, seed=s)) for s in _SEEDS]
    return [(s, i, PROBLEMS[ID].template(i.params)) for s, i in insts]


def _read(card):
    """(m, c) off "g(x) = -\\frac{1}{2}x + 3"."""
    m = re.fullmatch(
        r"g\(x\) = (-?)(?:\\frac\{(\d+)\}\{(\d+)\}|(\d*))x ([+-]) (\d+)",
        card.display_math,
    )
    size = R(int(m[2]), int(m[3])) if m[2] else R(m[4] or 1)
    return (-size if m[1] else size), int(m[5] + m[6])


def _solve(m, c):
    """The six answers, from the printed line alone."""
    undone = sympy.solve(sympy.Eq(m * x + c, sympy.Symbol("k")), x)[0]
    g_inv = undone.subs(sympy.Symbol("k"), x)
    (a,) = sympy.solve(sympy.Eq(m * x + c, g_inv), x)
    (x1, y1), (x2, y2), (x3, y3) = (a, m * a + c), (0, c), (c, 0)
    area = abs(x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2)) / 2
    return c, g_inv, a, m * a + c, sympy.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2), area


def test_every_answer_matches_an_independent_solve():
    for seed, inst, card in _draws():
        for key, want in zip(_KEYS, _solve(*_read(card))):
            assert sympy.simplify(inst.params[key] - want) == 0, (seed, key)


def test_the_source_paper():
    p = module.source_params()
    got = [p[k] for k in _KEYS]
    assert got == [6, x / 2 - 3, -6, -6, 6 * sympy.sqrt(5), 54]
    card = PROBLEMS[ID].template(p)
    assert card.display_math == "g(x) = 2x + 6"
    assert [s.marks for s in card.subparts] == [1, 2, 3, 2, 5]


def test_the_memo_adds_up_to_the_marks_of_each_part():
    for seed, _, card in _draws():
        for part in card.subparts:
            ticks = [
                (getattr(s, "hand", 0), getattr(s, "engine", 0))
                for s in part.memo_steps
            ]
            assert sum(h + e for h, e in ticks) == part.marks, (seed, part.part)
            assert sum(e for _, e in ticks) == part.auto_marks, (seed, part.part)


def test_the_figure_does_not_print_the_answers():
    for seed, _, card in _draws():
        texts = re.findall(r"<text[^>]*>(.*?)</text>", card.graph_svg)
        words = [re.sub("<[^>]*>", "", t) for t in texts]
        assert sorted(words) == sorted(["x", "y", "y = x", "g", "g−1", *"ABC"]), seed


def test_draws_exercise_variety():
    ps = [i.params for _, i, _ in _draws()]
    assert {p["m"] for p in ps} == set(module.GRADIENTS)
    assert {p["a_x"] > 0 for p in ps} == {p["c"] > 0 for p in ps} == {True, False}


def test_the_model_replays_and_answers_what_is_graded():
    fam = MODELS[ID]
    keys = [s["param_key"] for s in PROBLEMS[ID].problem.verifier_spec]
    for seed, inst, _ in _draws():
        m = fam.model(inst.params)
        got = replay(m, fam.ops)
        assert all(same(got[k], v) for k, v in m.results().items()), seed
        assert [n for a in m.asks for n in a.answers] == keys == list(_KEYS)


def _marks(seed, texts):
    return [
        s["marks_awarded"]
        for s in grade(ID, seed, [{"value": str(t)} for t in texts])["steps"]
    ]


def test_answers_as_typed_are_right_and_the_slips_are_not():
    for seed, inst, card in _draws()[:25]:
        m, c = _read(card)
        right = _solve(m, c)
        assert _marks(seed, right) == [1] * 6, (seed, right)
        # g itself or 1/g for g⁻¹, the signs turned round, AB², twice the area
        area = right[5]
        slips = (-c, m * x + c, -right[2], -right[3], right[4] ** 2, 2 * area)
        assert _marks(seed, slips) == [0] * 6, (seed, slips)
        assert _marks(seed, (c, (x + c) / m, *right[2:]))[1] == 0, seed


# ── F1 predicate (independent, both directions) ───────────────────────────────


def test_every_draw_is_in_scope():
    for m in module.GRADIENTS:
        for t in module.meeting_points(m):
            inst = types.SimpleNamespace(params=module.drawn(m, t))
            assert line_and_inverse_in_scope(inst) == [], (m, t)


@pytest.mark.parametrize(
    "m, c, reason",
    [
        (0, 3, "no inverse"),
        (1, 3, "parallel"),
        (1, 0, "g is y = x"),
        (-1, 4, "its own inverse"),
        (2, 0, "one point"),
        (4, 2, "not a whole number"),
        (2, R(1, 2), "is not whole"),
        (2, 13, "is past"),
        (R(3, 4), 4, "is past"),
    ],
)
def test_the_predicate_rejects(m, c, reason):
    got = line_and_inverse_in_scope(types.SimpleNamespace(params={"m": m, "c": c}))
    assert any(reason in r for r in got), got
