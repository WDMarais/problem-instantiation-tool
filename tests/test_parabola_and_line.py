"""
Functions & Graphs — ``parabola_and_line`` (the shared-stem compound, NSC P1
parabola-and-line question).

The generator's arithmetic is never trusted: each instance is re-derived from the
*presented* f (expanded) and B's x with independent SymPy — the roots by
``solve``, D by completing the square, g through B and C by two-point gradient,
f ≥ g (or ≤) by ``solveset``, the largest gap by maximising f − g on [C, B], the
tangent point by f′(x) = m, and the k regions by the discriminant of
f(x) = mx + k — then all twelve values are round-tripped through the verifier.
The F1 predicate is exercised both ways: every draw is in scope, and each
out-of-scope construction is individually rejected.
"""

import types

import sympy

from content.problems.parabola_and_line import parabola_and_line
from content.scope.parabola_and_line import parabola_and_line_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_x = sympy.Symbol("x")
_k = sympy.Symbol("k")
_KEYS = [
    "x_roots",
    "d_x",
    "d_y",
    "range_set",
    "g_slope",
    "g_expr",
    "f_vs_g_set",
    "max_distance",
    "t_x",
    "t_y",
    "k_tangent",
    "k_two_set",
]
_SEEDS = range(150)


def _eng():
    return Engine(registry=InMemoryRegistry({parabola_and_line.id: parabola_and_line}))


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _independent(f, r) -> dict:
    """Re-solve every answer from the presented f and B = (r; 0)."""
    roots = sorted(sympy.solve(f, _x))
    a = sympy.Poly(f, _x).LC()
    dx = -sympy.Poly(f, _x).all_coeffs()[1] / (2 * a)  # x = −b/2a
    dy = f.subs(_x, dx)
    cy = f.subs(_x, 0)
    m = (0 - cy) / (r - 0)  # g through C(0; cy) and B(r; 0)
    g = m * _x + cy
    above = sympy.solveset((f - g >= 0) if a < 0 else (f - g <= 0), _x, sympy.S.Reals)
    gap = sympy.Abs(f - g)
    crit = sympy.solve(sympy.diff(f - g, _x), _x)
    tx = sympy.solve(sympy.diff(f, _x) - m, _x)[0]
    ty = f.subs(_x, tx)
    disc = sympy.discriminant(sympy.expand(f - (m * _x + _k)), _x)
    return {
        "x_roots": frozenset(roots),
        "d_x": dx,
        "d_y": dy,
        "range_set": sympy.solveset(
            (_k <= dy) if a < 0 else (_k >= dy), _k, sympy.S.Reals
        ),
        "g_slope": m,
        "g_expr": sympy.expand(g),
        "f_vs_g_set": above,
        "max_distance": max(gap.subs(_x, c) for c in crit),
        "t_x": tx,
        "t_y": ty,
        "k_tangent": sympy.solve(disc, _k)[0],
        "k_two_set": sympy.solveset(disc > 0, _k, sympy.S.Reals),
    }


# --- generator correctness (independently re-derived) -----------------------


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(parabola_and_line.id, seed=seed).params
        indep = _independent(p["f_expanded"], p["r"])
        for key in _KEYS:
            got, want = p[key], indep[key]
            if isinstance(want, (sympy.Set, frozenset)):
                assert got == want, (seed, key, got, want)
            else:
                assert sympy.simplify(sympy.sympify(got) - want) == 0, (seed, key)


def test_the_presented_points_sit_on_their_graphs():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(parabola_and_line.id, seed=seed).params
        f, g = p["f_expanded"], p["g_expr"]
        assert f.subs(_x, p["r"]) == 0 == g.subs(_x, p["r"])  # B on both
        assert f.subs(_x, 0) == p["c_y"] == g.subs(_x, 0)  # C on both
        assert f.subs(_x, p["s"]) == 0  # A on f
        assert all(int(c) == c for c in sympy.Poly(f, _x).all_coeffs())


def test_draws_exercise_variety():
    eng = _eng()
    seen_a, seen_r_sign, seen_side = set(), set(), set()
    for seed in _SEEDS:
        p = eng.instantiate(parabola_and_line.id, seed=seed).params
        seen_a.add(p["a"])
        seen_r_sign.add(p["r"] > 0)
        seen_side.add(p["s"] > p["r"])  # A right of B, or left
    assert seen_a == {-2, -1, 1, 2}
    assert seen_r_sign == {True, False}
    assert seen_side == {True, False}


# --- verifier round trip ----------------------------------------------------


def test_all_correct_scores_full_twelve():
    eng = _eng()
    for seed in range(20):
        r = _rate(eng.instantiate(parabola_and_line.id, seed=seed))
        assert r.marks_awarded == 12 == r.marks_possible, seed


def test_a_wrong_answer_loses_only_its_mark():
    inst = _eng().instantiate(parabola_and_line.id, seed=3)
    p = inst.params
    assert _rate(inst, {"k_tangent": p["k_tangent"] + 1}).marks_awarded == 11
    # the closed interval asked, given open: the end points are the mark
    lo, hi = p["f_vs_g_set"].left, p["f_vs_g_set"].right
    assert _rate(inst, {"f_vs_g_set": sympy.Interval.open(lo, hi)}).marks_awarded == 11


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(parabola_and_line.id, seed=seed)
        assert parabola_and_line_in_scope(inst) == []


def _fake(a, r, s):
    f = sympy.expand(a * (_x - r) * (_x - s))
    return types.SimpleNamespace(params={"f_expanded": f, "r": r})


def test_predicate_accepts_a_well_posed_construction():
    assert parabola_and_line_in_scope(_fake(-1, 2, -4)) == []


def test_predicate_rejects_a_root_at_the_origin():
    assert parabola_and_line_in_scope(_fake(-1, 2, 0))


def test_predicate_rejects_opposite_roots():
    assert parabola_and_line_in_scope(_fake(-1, 4, -4))  # D on C


def test_predicate_rejects_odd_half_answers():
    assert parabola_and_line_in_scope(_fake(1, 3, -5))  # B's x odd
    assert parabola_and_line_in_scope(_fake(1, 2, -3))  # roots' sum odd


def test_predicate_rejects_B_off_the_parabola():
    f = sympy.expand(-(_x - 2) * (_x + 4))
    assert parabola_and_line_in_scope(
        types.SimpleNamespace(params={"f_expanded": f, "r": 6})
    )


def test_predicate_rejects_a_graph_off_the_printable_scale():
    assert parabola_and_line_in_scope(_fake(-2, 8, 6))  # C = (0; −96)


# --- template + registration ------------------------------------------------


def test_template_builds_nine_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.functions import template_parabola_and_line

    p = _eng().instantiate(parabola_and_line.id, seed=2).params
    for detail in ("full", "short"):
        card = template_parabola_and_line(p, detail=detail)
        assert len(card.subparts) == 9
        assert card.graph_svg  # the shared drawing
        assert all(sp.memo_steps for sp in card.subparts)
    full = template_parabola_and_line(p)
    assert sum(sp.auto_marks for sp in full.subparts) == 12
    assert sum(sp.marks for sp in full.subparts) == 25
    assert parabola_and_line.id in PROBLEMS


# --- the problem model --------------------------------------------------------


def _model(seed):
    from content.problems.parabola_and_line import model

    return model(_eng().instantiate(parabola_and_line.id, seed=seed).params)


def test_model_answers_match_an_independent_solve():
    eng = _eng()
    for seed in range(60):
        p = eng.instantiate(parabola_and_line.id, seed=seed).params
        want = _independent(p["f_expanded"], p["r"])
        got = _model(seed).answers()
        assert list(got) == _KEYS
        for key in _KEYS:
            if isinstance(want[key], sympy.Set):
                assert got[key] == want[key].subs(_k, _x) or got[key] == want[key]
            elif isinstance(want[key], frozenset):
                assert got[key] == want[key], (seed, key)
            else:
                assert sympy.simplify(got[key] - want[key]) == 0, (seed, key)


def test_asks_follow_the_parts_and_answer_the_graded_keys():
    m = _model(1)
    graded = [(s["part"], s["param_key"]) for s in parabola_and_line.verifier_spec]
    assert [(a.key, n) for a in m.asks for n in a.answers] == graded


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
    # every in-scope draw once: a from 4 values, r and s from 8 each
    from content.problems.parabola_and_line import _A_CHOICES, _ROOTS, analyse, model
    from content.steps.parabola import OPS
    from problem_instantiation_tool.model import replay, same

    draws = 0
    for a in sorted(set(_A_CHOICES)):
        for r in _ROOTS:
            for s in _ROOTS:
                res = analyse(a, r, s)
                if res is None:
                    continue
                draws += 1
                m = model({"a": a, "r": r, "s": s, **res})
                got = replay(m, OPS)
                for name, value in m.results().items():
                    assert same(got[name], value), (a, r, s, name, got[name], value)
    assert draws > 50


def test_the_axis_with_the_wrong_sign_is_followed_through_to_d_and_the_range():
    # numbers only: x = b/2a instead of −b/2a, then f there and the range from it
    from content.steps.parabola import OPS
    from problem_instantiation_tool.model import check

    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(parabola_and_line.id, seed=seed).params
        f, a = p["f_expanded"], p["a"]
        dx = -p["d_x"]
        dy = f.subs(_x, dx)
        rng = sympy.Interval(-sympy.oo, dy) if a < 0 else sympy.Interval(dy, sympy.oo)
        typed = {"d_x": dx, "d_y": dy, "range_set": rng}
        status = {v.name: v.status for v in check(_model(seed), OPS, typed)}
        assert status["d_x"] == "wrong", seed  # r + s ≠ 0, so the slip moves D
        assert status["d_y"] == "follow_through", seed
        assert status["range_set"] == "follow_through", seed


def test_b_taken_as_the_other_root_is_followed_through_to_g():
    # numbers only: the line drawn through A instead of B, from the right roots
    from content.steps.parabola import OPS
    from problem_instantiation_tool.model import check

    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(parabola_and_line.id, seed=seed).params
        cy, wrong_b = p["c_y"], p["s"]
        m = sympy.Rational(cy, -wrong_b)
        typed = {"x_roots": p["x_roots"], "b_x": wrong_b, "g_slope": m}
        typed["g_expr"] = m * _x + cy
        status = {v.name: v.status for v in check(_model(seed), OPS, typed)}
        assert status["x_roots"] == "correct", seed
        assert status["b_x"] == "wrong", seed
        assert status["g_slope"] == "follow_through", seed
        assert status["g_expr"] == "follow_through", seed
