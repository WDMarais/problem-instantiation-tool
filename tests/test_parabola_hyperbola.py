"""
parabola_hyperbola (2023 Nov P1 Q5): f in vertex form, g = d/x through B, its
turning point, and a line h = mx + k.

The generator's answers are never trusted: they are recomputed from what the card
prints (f, m and the quadrant R is named in) by other routes. B comes from the
expanded f's −b/2a; the f·g set from testing a point in each piece between the
critical values; the k set from where the quadratic in x has no real root, found
by testing k; R from the quadratic formula at the end of that set. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import types

import sympy

from content.problems import parabola_hyperbola as module
from content.problems.parabola_hyperbola import parabola_hyperbola
from content.scope.parabola_hyperbola import parabola_hyperbola_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_X = sympy.Symbol("x")
_KEYS = ["tp_x", "tp_y", "c_y", "d", "g_range", "product_set", "k_set", "t"]


def _eng():
    return Engine(
        registry=InMemoryRegistry({parabola_hyperbola.id: parabola_hyperbola})
    )


def _all(n=200):
    eng = _eng()
    return [(s, eng.instantiate(parabola_hyperbola.id, seed=s)) for s in range(n)]


def _product_set(f, d) -> sympy.Set:
    """f·(d/x) ≤ 0 by testing a point in each piece between the critical values
    (f's roots and 0), and each root itself."""
    cuts = sorted(set(sympy.solve(f, _X)) | {0})
    edges = [cuts[0] - 1, *cuts, cuts[-1] + 1]
    out = sympy.S.EmptySet
    for lo, hi in zip(edges, edges[1:]):
        mid = (lo + hi) / 2
        if f.subs(_X, mid) * d / mid <= 0:
            left = -sympy.oo if lo == edges[0] else lo
            right = sympy.oo if hi == edges[-1] else hi
            out |= sympy.Interval.open(left, right)
    for r in sympy.solve(f, _X):
        if r != 0:
            out |= sympy.FiniteSet(r)
    return out


def _solve(p) -> dict:
    f = sympy.expand(p["f_expr"])
    A, B, _ = sympy.Poly(f, _X).all_coeffs()
    bx = -B / (2 * A)
    by = f.subs(_X, bx)
    d = bx * by
    m = p["m"]

    # mx + k = d/x has no root: test integer k until it first does
    def misses(k):
        return k * k + 4 * m * d < 0

    hi = next(k for k in range(0, 1000) if not misses(k))
    k_set = sympy.Interval.open(-hi, hi)
    k = hi if p["quadrant"] == "first" else -hi
    a2, b2, c2 = m, k, -d
    rx = (-b2 + sympy.sqrt(b2 * b2 - 4 * a2 * c2)) / (2 * a2)
    ry = d / rx
    return {
        "tp_x": bx,
        "tp_y": by,
        "c_y": f.subs(_X, 0),
        "d": d,
        "g_range": sympy.S.Reals - sympy.FiniteSet(0),
        "product_set": _product_set(f, d),
        "k_set": k_set,
        "t": ry - f.subs(_X, rx),
    }


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        indep = _solve(p)
        for key in _KEYS:
            got, want = p[key], indep[key]
            if isinstance(want, sympy.Set):
                assert (
                    sympy.simplify(got.symmetric_difference(want)) == sympy.S.EmptySet
                ), (
                    seed,
                    key,
                    got,
                    want,
                )
            else:
                assert sympy.simplify(got - want) == 0, (seed, key, got, want)


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P1 Q5: a = −½, B = (1; 8), intercepts −3 and 5, h = −2x + k
    r = module._results({"a": sympy.Rational(-1, 2), "p": 1, "w": 4, "q": 8, "s": 2})
    assert r["x_roots"] == (-3, 5)
    assert (r["tp_x"], r["tp_y"], r["c_y"], r["d"]) == (1, 8, sympy.Rational(15, 2), 8)
    assert r["product_set"] == sympy.Union(
        sympy.Interval.Ropen(-3, 0), sympy.Interval(5, sympy.oo)
    )
    assert r["m"] == -2
    assert r["k_set"] == sympy.Interval.open(-8, 8)
    assert (r["r_x"], r["r_y"], r["f_at_r"]) == (2, 4, sympy.Rational(15, 2))
    assert r["t"] == sympy.Rational(-7, 2)


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {(p["a"] > 0, p["quadrant"]) for p in ps} == {
        (o, q) for o in (True, False) for q in ("first", "fourth")
    }
    assert {p["p"] > 0 for p in ps} == {True, False}
    assert {p["a"] for p in ps} == set(module.A_CHOICES)
    # the coincidences stay, at their natural rate, and none takes over
    origin = sum(p["c_y"] == 0 for p in ps)
    r_is_b = sum((p["r_x"], p["r_y"]) == (p["tp_x"], p["tp_y"]) for p in ps)
    assert 0 < origin < 0.3 * len(ps)
    assert 0 < r_is_b < 0.25 * len(ps)


def test_all_correct_scores_full_and_a_slip_loses_its_mark():
    for seed, inst in _all(20):
        p = inst.params
        assert _rate(inst).marks_awarded == 8 == _rate(inst).marks_possible, seed
        closed = sympy.Interval(p["k_set"].inf, p["k_set"].sup)
        assert _rate(inst, {"k_set": closed}).marks_awarded == 7, seed
        assert _rate(inst, {"d": -p["d"]}).marks_awarded == 7, seed
        assert _rate(inst, {"t": -p["t"]}).marks_awarded == 7 or p["t"] == 0, seed
        # 0 belongs to no answer: g is not defined there
        with_zero = p["product_set"] | sympy.FiniteSet(0)
        assert _rate(inst, {"product_set": with_zero}).marks_awarded == 7, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert parabola_hyperbola_in_scope(inst) == [], seed


def _fake(f, m, quadrant="first"):
    return types.SimpleNamespace(params={"f_expr": f, "m": m, "quadrant": quadrant})


_SOURCE_F = -sympy.Rational(1, 2) * (_X - 1) ** 2 + 8


def test_predicate_accepts_the_source_construction():
    assert parabola_hyperbola_in_scope(_fake(_SOURCE_F, -2)) == []


def test_predicate_rejects_a_line_that_always_meets_g():
    assert parabola_hyperbola_in_scope(_fake(_SOURCE_F, 2))


def test_predicate_rejects_a_bound_that_is_not_whole():
    # −4md = 3·4·8 = 96, not a square
    assert parabola_hyperbola_in_scope(_fake(_SOURCE_F, -3))


def test_predicate_rejects_fractional_intercepts():
    assert parabola_hyperbola_in_scope(_fake(-((_X - 1) ** 2) + 2, -2))


def test_predicate_rejects_the_wrong_quadrant():
    assert parabola_hyperbola_in_scope(_fake(_SOURCE_F, -2, quadrant="fourth"))


def test_the_card_prints_f_and_the_method():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.functions import template_parabola_hyperbola

    for _, inst in _all(60):
        p = inst.params
        card = template_parabola_hyperbola(p)
        r1, r2 = p["x_roots"]
        assert f"$({r1};\\ 0)$ and $({r2};\\ 0)$" in card.instruction
        lens = [len(sp.memo_steps) for sp in card.subparts]
        assert lens[4] >= 3 and lens[5] >= 5 and lens[6] >= 4
        assert card.graph_svg and "<svg" in card.graph_svg
    assert PROBLEMS[parabola_hyperbola.id].template is template_parabola_hyperbola
