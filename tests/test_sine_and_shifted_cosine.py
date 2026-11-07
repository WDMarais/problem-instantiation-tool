"""
sine_and_shifted_cosine (2023 Nov P2 Q6): f = a·sin(bx) and g = c·cos(x + θ) on
[0°; 180°]. The answers are checked against an independent solve: the curves
sampled on a fine grid (g's range, where f·g has a sign, where f + e ≤ 0 or ≥ 0),
the whole degrees searched for D(k; d) on p = −f and for A, and the shift compared
with c·cos(x + θ + s) at sample points; then the grader, the model and the card.
Numbers only.
"""

import math

import pytest
import sympy

from content.problems import sine_and_shifted_cosine as module
from content.problems.sine_and_shifted_cosine import sine_and_shifted_cosine
from content.steps import trig_graphs as tg
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [s["param_key"] for s in sine_and_shifted_cosine.verifier_spec]


def _eng():
    return Engine(
        registry=InMemoryRegistry({sine_and_shifted_cosine.id: sine_and_shifted_cosine})
    )


def _all_params(n=150):
    eng = _eng()
    return [
        (seed, eng.instantiate(sine_and_shifted_cosine.id, seed=seed).params)
        for seed in range(n)
    ]


def _sin(x):
    return math.sin(math.radians(x))


def _cos(x):
    return math.cos(math.radians(x))


def _grid(step=0.25):
    """Points strictly inside (0, 180), off every whole degree."""
    x = 0.13
    while x < 180:
        yield x
        x += step


def _pieces(s):
    parts = s.args if isinstance(s, sympy.Union) else (s,)
    assert all(isinstance(iv, sympy.Interval) for iv in parts), s
    return [
        (float(iv.start), float(iv.end), iv.left_open, iv.right_open) for iv in parts
    ]


def _inside(pieces, x):
    return any(
        (lo < x if lo_open else lo <= x) and (x < hi if hi_open else x <= hi)
        for lo, hi, lo_open, hi_open in pieces
    )


def _fns(p):
    def f(x):
        return p["a"] * _sin(p["b"] * x)

    def g(x):
        return p["c"] * _cos(x + p["theta"])

    return f, g


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        f, g = _fns(p)
        assert int(p["answer_period"]) * p["b"] == 360, seed

        ys = [g(x / 4) for x in range(0, 721)]
        rng = p["answer_range"]
        assert float(rng.start) == pytest.approx(min(ys), abs=1e-9), seed
        assert float(rng.end) == pytest.approx(max(ys), abs=1e-9), seed

        sign = 1 if p["prod_rel"] == "gt" else -1
        pieces = _pieces(p["answer_prod"])
        assert all(_inside(pieces, x) == (sign * f(x) * g(x) > 0) for x in _grid()), (
            seed
        )

        sign = -1 if p["level_rel"] == "le" else 1
        pieces = _pieces(p["answer_level"])
        assert all(
            _inside(pieces, x) == (sign * (f(x) + p["e"]) >= 0) for x in _grid()
        ), seed

        want_k = [k for k in range(181) if abs(-f(k) - p["d"]) < 1e-9]
        assert [int(k) for k in p["answer_k"]] == want_k, seed

        xs = [x for x in range(181) if abs(f(x) + p["e"]) < 1e-9]
        assert p["point_a"] == (xs[0], -p["e"]), seed

        h = sympy.lambdify(tg.X, p["answer_shift"])
        for x in (-150.3, -20.7, 33.9, 121.1):
            want = p["c"] * _cos(x + p["theta"] + p["shift"])
            assert h(math.radians(x)) == pytest.approx(want), seed


def test_the_shift_lands_on_a_single_sine_or_cosine():
    for seed, p in _all_params():
        h = p["answer_shift"]
        assert h in {s * fn(tg.X) for s in (1, -1) for fn in (sympy.sin, sympy.cos)}, (
            seed,
            h,
        )
        assert 0 < abs(p["shift"]) < 180, seed


def test_draws_reach_every_shape():
    ps = [p for _, p in _all_params(400)]
    assert {len(p["answer_k"]) for p in ps} == {1, 2, 4}
    assert {(p["prod_rel"], p["level_rel"]) for p in ps} == {
        (r, s) for r in ("gt", "lt") for s in ("le", "ge")
    }
    assert {p["answer_shift"] for p in ps} == {
        s * fn(tg.X) for s in (1, -1) for fn in (sympy.sin, sympy.cos)
    }
    assert len({p["answer_range"] for p in ps}) >= 6
    assert all(p["answer_prod"] != sympy.EmptySet for p in ps)
    assert all(p["answer_level"] != sympy.EmptySet for p in ps)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    vals["answer_k"] = frozenset(vals["answer_k"])  # a student submits a set
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_ten_and_a_slip_loses_only_its_marks():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(sine_and_shifted_cosine.id, seed=seed))
        assert r.marks_awarded == 10 == r.marks_possible, seed
    inst = eng.instantiate(sine_and_shifted_cosine.id, seed=0)
    p = inst.params
    # the closed interval where the source's answer is open
    opened = sympy.Union(*(sympy.Interval(a, b) for a, b in p["prod_intervals"]))
    assert _rate(inst, {"answer_prod": opened}).marks_awarded == 8
    # the inequality the wrong way round
    wrong_way = sympy.Interval(0, 180) - p["answer_level"]
    assert _rate(inst, {"answer_level": wrong_way}).marks_awarded == 8
    # the shift the other way
    other = tg.shifted_cosine(p["c"], p["theta"], -p["shift"])
    assert _rate(inst, {"answer_shift": other}).marks_awarded == 8


def test_k_earns_a_mark_per_value_up_to_two():
    eng = _eng()
    seen = set()
    for seed in range(200):
        inst = eng.instantiate(sine_and_shifted_cosine.id, seed=seed)
        ks = inst.params["answer_k"]
        if len(ks) < 2 or len(ks) in seen:
            continue
        seen.add(len(ks))
        assert _rate(inst, {"answer_k": ks[:1]}).marks_awarded == 9, seed
        assert _rate(inst, {"answer_k": ks[:2]}).marks_awarded == 10, seed
    assert seen == {2, 4}


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(40):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    spec = sine_and_shifted_cosine.verifier_spec
    for seed, p in _all_params(20):
        m = module.model(p)
        assert [a.key for a in m.asks] == [s["part"] for s in spec]
        assert [k for a in m.asks for k in a.answers] == _KEYS
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


# --- the card ---------------------------------------------------------------


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_builds_six_parts_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_sine_and_shifted_cosine

    for _, p in _all_params(30):
        card = template_sine_and_shifted_cosine(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [1, 2, 2, 2, 3, 2]
        assert [sp.auto_marks for sp in card.subparts] == [1, 1, 2, 2, 2, 2]
        assert all(sp.memo_steps for sp in card.subparts)
        assert card.graph_svg
        assert (
            card.subparts[0].memo_steps[-1].endswith(f"= {p['answer_period']}^\\circ")
        )
        last_k = card.subparts[4].memo_steps[-1]
        assert last_k.startswith("k = ") and last_k.count("^\\circ") == len(
            p["answer_k"]
        )
    assert PROBLEMS[sine_and_shifted_cosine.id].template is (
        template_sine_and_shifted_cosine
    )
