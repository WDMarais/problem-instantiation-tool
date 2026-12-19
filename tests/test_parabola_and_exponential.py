"""
Functions & Graphs — ``parabola_and_exponential`` (the shared-stem compound, NSC P1
parabola-and-exponential question).

The generator's arithmetic is never trusted: each instance is re-derived from the
*presented* g, f's sign and DT with independent SymPy — D from g′ = 0, the roots by
``solve``, monotonicity and f's range by ``solveset``, the k interval by counting
the roots of g(x) = k on a grid, b from b^{x_D} = DT, and h⁻¹ by solving
x = h(y) — then all ten marks are round-tripped through the verifier. The F1
predicate is exercised both ways: every draw is in scope, and each out-of-scope
construction is individually rejected.
"""

import types

import sympy

from content.problems.parabola_and_exponential import (
    _STEMS,
    analyse,
    parabola_and_exponential,
)
from content.scope.parabola_and_exponential import parabola_and_exponential_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_x = sympy.Symbol("x", real=True)
_y = sympy.Symbol("y", positive=True)
_KEYS = [
    "d_x",
    "d_y",
    "monotone_set",
    "x_roots",
    "k_set",
    "range_set",
    "base",
    "q",
    "h_inverse",
]
_SEEDS = range(150)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {parabola_and_exponential.id: parabola_and_exponential}
        )
    )


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _k_interval_by_counting(g, side: int) -> sympy.Interval:
    """The k for which g(x) = k has two distinct roots on ``side`` of the y-axis,
    found by testing every half-integer k with the discriminant and Vieta (both
    roots on one side: product > 0, sum on that side), then checking the
    endpoints both ways."""
    A, B, C = sympy.Poly(g, _x).all_coeffs()

    def two_on_side(k) -> bool:
        c = C - k
        return B * B - 4 * A * c > 0 and c / A > 0 and side * (-B / A) > 0

    good = [
        sympy.Rational(n, 2)
        for n in range(-80, 81)
        if two_on_side(sympy.Rational(n, 2))
    ]
    lo, hi = min(good) - sympy.Rational(1, 2), max(good) + sympy.Rational(1, 2)
    assert not two_on_side(lo) and not two_on_side(hi)
    return sympy.Interval.open(lo, hi)


def _independent(p) -> dict:
    g = p["g_expr"].subs(sympy.Symbol("x"), _x)
    (xd,) = sympy.solve(sympy.diff(g, _x), _x)
    yd = g.subs(_x, xd)
    dg = sympy.diff(g, _x)
    word = p["monotone"]
    mono = sympy.solveset(dg > 0 if word == "increasing" else dg < 0, _x, sympy.S.Reals)
    (b,) = [s for s in sympy.solve(sympy.Symbol("b") ** xd - p["dt"]) if s.is_positive]
    f = p["f_sign"] * b**_x + yd
    t = sympy.Symbol("t", real=True)
    # f's range: the values it takes, as the image over the reals
    rng = sympy.imageset(sympy.Lambda(t, f.subs(_x, t)), sympy.S.Reals)
    hinv = sympy.solve(sympy.Eq(sympy.Symbol("X", positive=True), b**_y), _y)[0]
    return {
        "d_x": xd,
        "d_y": yd,
        "monotone_set": mono,
        "x_roots": frozenset(sympy.solve(g, _x)),
        "k_set": _k_interval_by_counting(g, 1 if xd > 0 else -1),
        "range_set": rng,
        "base": b,
        "q": yd,
        "h_inverse": hinv.subs(sympy.Symbol("X", positive=True), sympy.Symbol("x")),
    }


# --- generator correctness (independently re-derived) -----------------------


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(parabola_and_exponential.id, seed=seed).params
        indep = _independent(p)
        for key in _KEYS:
            got, want = p[key], indep[key]
            if isinstance(want, (sympy.Set, frozenset)):
                assert got == want, (seed, key, got, want)
            else:
                assert sympy.simplify(sympy.sympify(got) - want) == 0, (seed, key)


def test_DT_and_the_two_images_of_T():
    # T at D's x on f; T′ on h = b^x; T″ on h⁻¹ swaps it
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(parabola_and_exponential.id, seed=seed).params
        x = sympy.Symbol("x")
        xd, f = p["d_x"], p["f_expr"]
        assert f.subs(x, xd) == p["t_y"]
        assert abs(p["t_y"] - p["d_y"]) == p["dt"]
        assert p["h_expr"].subs(x, xd) == p["dt"]
        assert p["t2"] == (p["dt"], xd)
        assert sympy.simplify(p["h_inverse"].subs(x, p["dt"]) - xd) == 0


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q4: g = −x² + 2x + 3, DT = 3/2 (numbers, not words)
    res = analyse(-1, -1, 3)
    assert (res["d_x"], res["d_y"]) == (1, 4)
    assert res["x_roots"] == frozenset((-1, 3))
    assert res["increasing_set"] == sympy.Interval.open(-sympy.oo, 1)
    assert res["k_set"] == sympy.Interval.open(3, 4)
    assert res["range_set"] == sympy.Interval.open(-sympy.oo, 4)
    assert res["root_sign"] == "positive"


def test_draws_exercise_variety():
    eng = _eng()
    seen = {"opens": set(), "side": set(), "base": set(), "word": set()}
    for seed in _SEEDS:
        p = eng.instantiate(parabola_and_exponential.id, seed=seed).params
        seen["opens"].add(p["a"] > 0)
        seen["side"].add(p["root_sign"])
        seen["base"].add(p["base"] > 1)
        seen["word"].add(p["monotone"])
    assert seen["opens"] == {True, False}
    assert seen["side"] == {"positive", "negative"}
    assert seen["base"] == {True, False}
    assert seen["word"] == {"increasing", "decreasing"}
    assert len(_STEMS) >= 40


# --- verifier round trip ----------------------------------------------------


def test_all_correct_scores_full_ten():
    eng = _eng()
    for seed in range(20):
        r = _rate(eng.instantiate(parabola_and_exponential.id, seed=seed))
        assert r.marks_awarded == 10 == r.marks_possible, seed


def test_a_wrong_answer_loses_only_its_marks():
    inst = _eng().instantiate(parabola_and_exponential.id, seed=3)
    p = inst.params
    assert _rate(inst, {"base": 1 / p["base"]}).marks_awarded == 9
    closed = sympy.Interval(p["k_set"].inf, p["k_set"].sup)
    assert _rate(inst, {"k_set": closed}).marks_awarded == 8  # endpoints: 2 marks
    x = sympy.Symbol("x")
    wrong_log = sympy.log(x) / sympy.log(1 / p["base"])
    assert _rate(inst, {"h_inverse": wrong_log}).marks_awarded == 9


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(parabola_and_exponential.id, seed=seed)
        assert parabola_and_exponential_in_scope(inst) == []


def _fake(g, dt, sign=-1, f=None, root_sign="positive"):
    x = sympy.Symbol("x")
    g = sympy.expand(g)
    if f is None:
        (xd,) = sympy.solve(sympy.diff(g, x), x)
        b = sympy.Rational(dt) ** sympy.Rational(1, xd)
        f = sign * b**x + g.subs(x, xd)
    return types.SimpleNamespace(
        params={
            "g_expr": g,
            "dt": sympy.Rational(dt),
            "f_sign": sign,
            "f_expr": f,
            "root_sign": root_sign,
        }
    )


_X = sympy.Symbol("x")


def test_predicate_accepts_the_source_construction():
    g = -(_X**2) + 2 * _X + 3
    assert parabola_and_exponential_in_scope(_fake(g, sympy.Rational(3, 2))) == []


def test_predicate_rejects_D_on_the_y_axis():
    # T would be f's y-intercept: DT = 1 whatever the base
    assert parabola_and_exponential_in_scope(_fake(-(_X**2) + 4, 1, f=-(2**_X) + 4))


def test_predicate_rejects_a_fractional_root():
    assert parabola_and_exponential_in_scope(_fake(-(2 * _X - 1) * (_X - 3), 2))


def test_predicate_rejects_an_irrational_base():
    # D at x = 2, DT = 2: b = √2
    g = -(_X - 1) * (_X - 3)
    bad = _fake(g, 2, f=-(sympy.sqrt(2) ** _X) + 1)
    assert parabola_and_exponential_in_scope(bad)


def test_predicate_rejects_a_base_of_one():
    g = -(_X + 1) * (_X - 3)
    assert parabola_and_exponential_in_scope(_fake(g, 1, f=-(1**_X) + 4))


def test_predicate_rejects_the_wrong_root_sign():
    g = -(_X + 1) * (_X - 3)  # D at x = 1: positive roots
    assert parabola_and_exponential_in_scope(_fake(g, 2, root_sign="negative"))


def test_predicate_rejects_f_off_the_asymptote():
    g = -(_X + 1) * (_X - 3)  # D(1; 4)
    assert parabola_and_exponential_in_scope(_fake(g, 2, f=-(2**_X) + 3))


# --- template + registration ------------------------------------------------


def test_template_builds_nine_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.functions import template_parabola_and_exponential

    p = _eng().instantiate(parabola_and_exponential.id, seed=2).params
    for detail in ("full", "short"):
        card = template_parabola_and_exponential(p, detail=detail)
        assert len(card.subparts) == 9
        assert card.graph_svg
        assert all(sp.memo_steps for sp in card.subparts)
    full = template_parabola_and_exponential(p)
    assert sum(sp.auto_marks for sp in full.subparts) == 10
    assert sum(sp.marks for sp in full.subparts) == 21
    assert parabola_and_exponential.id in PROBLEMS


# --- the problem model --------------------------------------------------------


def _ops():
    from content.steps import exponential, parabola

    return {**parabola.OPS, **exponential.OPS}


def _model(seed):
    from content.problems.parabola_and_exponential import model

    return model(_eng().instantiate(parabola_and_exponential.id, seed=seed).params)


class _Scripted:
    """An rng whose choices are given in order, to walk the whole draw space."""

    def __init__(self, picks):
        self._picks = list(picks)

    def choice(self, options):
        pick = self._picks.pop(0)
        assert pick in options, (pick, options)
        return pick


def _every_draw():
    from content.problems.parabola_and_exponential import _gen, bases_for

    for a, r, s in _STEMS:
        for base in bases_for(analyse(a, r, s)["d_x"]):
            for word in ("increasing", "decreasing"):
                yield _gen(_Scripted([a, (r, s), base, word]))


def test_the_two_catalogues_do_not_share_an_op_name():
    from content.steps import exponential, parabola

    assert not set(parabola.OPS) & set(exponential.OPS)


def test_model_answers_are_the_graded_values():
    # the graded values are checked against an independent solve above
    eng = _eng()
    for seed in range(60):
        p = eng.instantiate(parabola_and_exponential.id, seed=seed).params
        got = _model(seed).answers()
        assert list(got) == _KEYS
        for key in _KEYS:
            assert got[key] == p[key], (seed, key)


def test_asks_follow_the_parts_and_answer_the_graded_keys():
    m = _model(1)
    graded = [
        (s["part"], s["param_key"]) for s in parabola_and_exponential.verifier_spec
    ]
    assert [(a.key, n) for a in m.asks for n in a.answers] == graded
    assert [a.key for a in m.asks if not a.answers] == ["is_function", "sketch"]


def test_every_named_move_input_resolves():
    for seed in range(40):
        m = _model(seed)
        known = set(m.givens)
        for ask in m.asks:
            known |= set(ask.givens)
            for move in ask.moves:
                for value in move.inputs.values():
                    names = value if isinstance(value, tuple) else (value,)
                    for name in names:
                        if isinstance(name, str):
                            assert name in known, (seed, ask.key, move.op, name)
                known |= set(move.results)


def test_replaying_the_shared_ops_gives_every_stored_result():
    # every draw once: each stem, each base its D allows, both words for 4.2
    from content.problems.parabola_and_exponential import model
    from problem_instantiation_tool.model import replay, same

    ops, draws = _ops(), 0
    for p in _every_draw():
        draws += 1
        m = model(p)
        got = replay(m, ops)
        for name, value in m.results().items():
            assert same(got[name], value), (p["g_expr"], name, got[name], value)
    assert draws > 400


def test_the_axis_with_the_wrong_sign_is_followed_through_the_parts_that_use_d():
    # numbers only: x = b/2a instead of −b/2a, then g there, and the monotone
    # set, the k interval and f's range worked honestly from that D
    from problem_instantiation_tool.model import check

    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(parabola_and_exponential.id, seed=seed).params
        g, a, sign = p["g_expr"], p["a"], p["f_sign"]
        dx = -p["d_x"]
        dy = g.subs(sympy.Symbol("x"), dx)
        left = sympy.Interval.open(-sympy.oo, dx)
        right = sympy.Interval.open(dx, sympy.oo)
        rises_left = a < 0
        mono = left if (p["monotone"] == "increasing") == rises_left else right
        typed = {
            "d_x": dx,
            "d_y": dy,
            "monotone_set": mono,
            "k_set": sympy.Interval.open(*sorted((p["c_y"], dy))),
            "range_set": (
                sympy.Interval.open(-sympy.oo, dy)
                if sign < 0
                else sympy.Interval.open(dy, sympy.oo)
            ),
        }
        status = {v.name: v.status for v in check(_model(seed), _ops(), typed)}
        assert status["d_x"] == "wrong", seed  # D is off the y-axis
        for name in ("d_y", "monotone_set", "k_set", "range_set"):
            assert status[name] == "follow_through", (seed, name)


def test_a_wrong_base_in_4_6_does_not_carry_into_h_inverse():
    # numbers only: 4.8 prints f with its numbers in, so h⁻¹ is marked against
    # that f whatever base the student found in 4.6
    from problem_instantiation_tool.model import check

    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(parabola_and_exponential.id, seed=seed).params
        wrong = p["base"] + 1
        x = sympy.Symbol("x")
        for h_inv, want in (
            (p["h_inverse"], "correct"),
            (sympy.log(x, wrong), "wrong"),
        ):
            typed = {"base": wrong, "h_inverse": h_inv}
            status = {v.name: v.status for v in check(_model(seed), _ops(), typed)}
            assert status["base"] == "wrong", seed
            assert status["h_inverse"] == want, seed
