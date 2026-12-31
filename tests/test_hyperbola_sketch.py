"""
A hyperbola sketched from its equation: ``hyperbola_sketch`` (2021 Nov P1 Q5, 2024
May/June P1 4.3 and 4.4).

The generator's answers are never trusted: f is read off the printed card and every
answer is checked against it in exact fractions (the intercepts and the x-values by
putting numbers into f, the axis by reflecting points of f in it). Marks are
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
from content.problems import hyperbola_sketch as module
from content.scope.hyperbola_sketch import hyperbola_sketch_in_scope
from problem_instantiation_tool.model import replay, same
from worksheets.generate import PROBLEMS
from worksheets.grading import grade
from worksheets.variants import _engine

ID = "hyperbola_sketch"
_SEEDS = range(1, 121)
_KEYS = ("x_asymptote", "y_asymptote", "domain", "x_int", "y_int", "xs", "axis")
x = sympy.Symbol("x")


@functools.cache
def _draws():
    insts = [(s, _engine().instantiate(ID, seed=s)) for s in _SEEDS]
    return [(s, i, PROBLEMS[ID].template(i.params)) for s, i in insts]


def _read(card):
    """a, m, q and the inequality sign, as printed."""
    a, away, q = re.fullmatch(
        r"f\(x\) = \\dfrac\{(-?\d+)\}\{x ([+-] \d+)\} ([+-] \d+)", card.display_math
    ).groups()
    sign = re.search(r"f\(x\) (\\\w+) 0", card.subparts[5].instruction)[1]
    whole = int(a), -int(away.replace(" ", "")), int(q.replace(" ", ""))
    return *whole, {r"\ge": ">=", r"\le": "<="}[sign]


def _f(a, m, q, at):
    return Fraction(a) / (Fraction(at) - m) + q


def _frac(v):
    return Fraction(int(v.p), int(v.q))


def test_every_answer_fits_the_printed_equation():
    for seed, inst, card in _draws():
        p, (a, m, q, _) = inst.params, _read(card)
        assert (p["x_asymptote"], p["y_asymptote"]) == (m, q), seed
        assert p["domain"] == sympy.S.Reals - sympy.FiniteSet(m), seed
        assert _f(a, m, q, _frac(sympy.sympify(p["x_int"]))) == 0, seed
        assert _f(a, m, q, 0) == _frac(sympy.sympify(p["y_int"])), seed


def test_the_axis_reflects_f_onto_itself_and_falls():
    for seed, inst, card in _draws():
        a, m, q, _ = _read(card)
        axis = sympy.Poly(inst.params["axis"], x)
        slope, c = axis.all_coeffs()
        assert slope == -1, seed
        for at in (m + 1, m - 2, m + 5):
            y = _f(a, m, q, at)
            # (x; y) reflected in y = −x + c is (c − y; c − x)
            assert _f(a, m, q, int(c) - y) == int(c) - at, (seed, at)


def test_the_x_values_are_those_that_make_the_printed_inequality_true():
    for seed, inst, card in _draws():
        a, m, q, sign = _read(card)
        xs, x_int = inst.params["xs"], _frac(sympy.sympify(inst.params["x_int"]))
        assert not xs.contains(m), seed
        close = Fraction(1, 100)
        near = [e + d for e in (x_int, m) for d in (-close, 0, close)]
        for at in {*near, (x_int + m) / 2, Fraction(-60), Fraction(60)} - {m}:
            y = _f(a, m, q, at)
            wanted = y >= 0 if sign == ">=" else y <= 0
            inside = xs.contains(sympy.Rational(at.numerator, at.denominator))
            assert bool(inside) is wanted, (seed, at)


def test_the_source_paper():
    p = module.source_params()
    half, third = sympy.Rational(7, 2), sympy.Rational(7, 3)
    assert [p[k] for k in ("x_asymptote", "y_asymptote", "x_int", "y_int")] == [
        3,
        2,
        half,
        third,
    ]
    assert p["axis"] == 5 - x
    card = PROBLEMS[ID].template(p)
    assert [s.marks for s in card.subparts] == [2, 1, 2, 2, 3, 2, 2]


def test_the_memo_adds_up_to_the_marks_of_each_part():
    for seed, _, card in _draws():
        for part in card.subparts:
            hand = sum(getattr(s, "hand", 0) for s in part.memo_steps)
            engine = sum(getattr(s, "engine", 0) for s in part.memo_steps)
            assert hand + engine == part.marks, (seed, part.part)
            assert engine == part.auto_marks, (seed, part.part)


def test_the_memo_writes_the_x_values_it_grades():
    for seed, inst, card in _draws():
        (line,) = [s for s in card.subparts[5].memo_steps if getattr(s, "engine", 0)]
        text = re.sub(r"\\frac\{(\d+)\}\{(\d+)\}", r"\1/\2", str(line))
        for tex, typed in ((r"\text{ or }", " or "), (r"\le", "<="), (r"\ge", ">=")):
            text = text.replace(tex, typed)
        right = _right(card)
        assert _marks(seed, (*right[:5], text, right[6]))[5] == 2, (seed, text)


def test_only_the_memo_has_a_figure_and_it_labels_what_is_asked():
    for seed, inst, card in _draws():
        assert card.graph_svg is None, seed
        p = inst.params
        svg = card.subparts[4].memo_svg
        texts = [
            re.sub("<[^>]*>", "", t)
            for t in re.findall(r"<text[^>]*>(.*?)</text>", svg)
        ]
        want = {
            f"x = {p['m']}",
            f"y = {p['q']}",
            f"({p['x_int']}; 0)",
            f"(0; {p['y_int']})",
        }
        assert want <= set(texts), (seed, texts)
        assert len(texts) == len(want) + 2, (seed, texts)  # and the axes' x and y


def test_a_graph_through_the_origin_is_kept_and_named():
    seen = [(a, m, q) for a, m, q in module.DRAWS if a == m * q]
    assert seen
    for draw in seen:
        card = PROBLEMS[ID].template(module.drawn(*draw, "le"))
        assert any("origin" in str(s) for s in card.subparts[3].memo_steps), draw


def test_draws_exercise_variety():
    ps = [i.params for _, i, _ in _draws()]
    assert {p["relation"] for p in ps} == {"ge", "le"}
    signs = {(p["a"] > 0, p["m"] > 0, p["q"] > 0) for p in ps}
    assert len(signs) == 8
    assert {isinstance(p["xs"], sympy.Interval) for p in ps} == {True, False}
    whole = sum(sympy.sympify(p["x_int"]).is_Integer for p in ps)
    assert 0 < whole < len(ps)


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


def _right(card):
    a, m, q, sign = _read(card)
    x_int, y_int = m - Fraction(a, q), _f(a, m, q, 0)
    lo, hi = sorted((x_int, Fraction(m)))
    # far out f has q's sign
    outside = (q > 0) == (sign == ">=")
    at_lo, at_hi = ("<=", "<") if lo == x_int else ("<", "<=")
    xs = (
        f"x {at_lo} {lo} or x {at_hi.replace('<', '>')} {hi}"
        if outside
        else f"{lo} {at_lo} x {at_hi} {hi}"
    )
    return (m, q, f"x < {m} or x > {m}", x_int, y_int, xs, f"-x + {m + q}")


def test_answers_as_typed_are_right_and_the_slips_are_not():
    for seed, _, card in _draws()[:25]:
        a, m, q, _ = _read(card)
        right = _right(card)
        assert _marks(seed, right) == [1, 1, 1, 1, 1, 2, 1], (seed, right)
        # the signs in the brackets, a domain with the asymptote in it, the sign of a/q
        # and of f(0)'s fraction, the ends the other way round, the rising axis
        ends = re.sub("<=?|>=?", lambda s: s[0][0] + "=" * (len(s[0]) == 1), right[5])
        slips = (
            -m,
            -q,
            f"x <= {m} or x > {m}",
            m + Fraction(a, q),
            q + Fraction(a, m),
            ends,
            f"x + {q - m}",
        )
        assert _marks(seed, slips) == [0] * 7, (seed, slips)


# ── F1 predicate (independent, both directions) ───────────────────────────────


def test_the_predicate_agrees_with_the_draw_over_the_whole_grid():
    for a in range(-12, 13):
        for m in range(-4, 5):
            for q in range(-4, 5):
                p = {"a": a, "m": m, "q": q, "relation": "ge"}
                got = hyperbola_sketch_in_scope(types.SimpleNamespace(params=p))
                assert (got == []) is ((a, m, q) in module.DRAWS), (a, m, q, got)


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"a": 0}, "straight line"),
        ({"m": 0}, "no y-intercept"),
        ({"q": 0}, "no x-intercept"),
        ({"a": sympy.Rational(1, 2)}, "not all whole"),
        ({"relation": "gt"}, "no inequality"),
        ({"a": 1, "m": 4}, "bend is too small"),
        ({"a": 12, "q": 1}, "too far out"),
    ],
)
def test_the_predicate_rejects(changes, reason):
    p = {"a": 4, "m": 2, "q": 3, "relation": "ge"} | changes
    got = hyperbola_sketch_in_scope(types.SimpleNamespace(params=p))
    assert any(reason in r for r in got), got
