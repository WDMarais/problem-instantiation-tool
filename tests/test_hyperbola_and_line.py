"""
Functions & Graphs — ``hyperbola_and_line`` (the shared-stem compound, NSC P1
hyperbola-and-line question).

The generator's arithmetic is never trusted: each instance is re-derived from the
*presented* f and g with independent SymPy — the domain by ``continuous_domain``,
the intercepts by ``solve`` and substitution, M from f's limits, g ∩ h by ``solve``,
f + g ≥ 0 by ``solveset``, and the two k by solving the triangle's area afresh —
then all nine marks are round-tripped through the verifier. The F1 predicate is
exercised both ways: every draw is in scope, and each out-of-scope construction is
individually rejected.
"""

import types

import pytest
import sympy

from content.problems.hyperbola_and_line import hyperbola_and_line
from content.scope.hyperbola_and_line import hyperbola_and_line_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_x = sympy.Symbol("x")
_k = sympy.Symbol("k", real=True)
_KEYS = [
    "domain_set",
    "b_y",
    "a_x",
    "h_expr",
    "gh_x",
    "gh_y",
    "f_plus_g_set",
    "k_set",
]
_SEEDS = range(150)


def _eng():
    return Engine(
        registry=InMemoryRegistry({hyperbola_and_line.id: hyperbola_and_line})
    )


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _independent(f, g, area) -> dict:
    """Re-solve every answer from the presented f and g and the printed area."""
    (xa,) = sympy.solve(f, _x)
    mx = sympy.solve(sympy.denom(sympy.together(f)), _x)[0]
    my = sympy.limit(f, _x, sympy.oo)
    h = _x + (my - mx)  # gradient 1 through M
    gh = sympy.solve(sympy.Eq(g, h), _x)[0]
    # right angle at D(k; 0): legs AD and the height up to g at x = k, squared so
    # no absolute value is solved
    ks = sympy.solve(((_k - xa) * g.subs(_x, _k) / 2) ** 2 - area**2, _k)
    return {
        "domain_set": sympy.calculus.util.continuous_domain(f, _x, sympy.S.Reals),
        "b_y": f.subs(_x, 0),
        "a_x": xa,
        "h_expr": h,
        "gh_x": gh,
        "gh_y": h.subs(_x, gh),
        "f_plus_g_set": sympy.solveset(f + g >= 0, _x, sympy.S.Reals),
        "k_set": frozenset(ks),
    }


# --- generator correctness (independently re-derived) -----------------------


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(hyperbola_and_line.id, seed=seed).params
        indep = _independent(p["f_expr"], p["g_expr"], p["area"])
        for key in _KEYS:
            got, want = p[key], indep[key]
            if isinstance(want, (sympy.Set, frozenset)):
                assert got == want, (seed, key, got, want)
            else:
                assert sympy.simplify(sympy.sympify(got) - want) == 0, (seed, key)


def test_minus_g_is_the_line_through_A_and_B():
    # the coupling that makes "use the graphs" work: f and −g meet at A and B
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(hyperbola_and_line.id, seed=seed).params
        f, g = p["f_expr"], p["g_expr"]
        assert f.subs(_x, p["a_x"]) == 0 == g.subs(_x, p["a_x"])  # A on both
        assert -g.subs(_x, 0) == p["b_y"] == f.subs(_x, 0)  # B on f and −g


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q5: a = −6, p = 2, q = −1 (numbers, not words)
    from content.problems.hyperbola_and_line import analyse

    res = analyse(-6, 2, -1)
    assert (res["a_x"], res["b_y"], res["gh_x"], res["gh_y"]) == (-8, -4, 6, 7)
    assert res["g_slope"] == sympy.Rational(1, 2)
    assert res["f_plus_g_set"] == sympy.Union(
        sympy.Interval.Ropen(-8, -2), sympy.Interval(0, sympy.oo)
    )


def test_draws_exercise_variety():
    eng = _eng()
    seen_a_sign, seen_slopes, seen_q_sign = set(), set(), set()
    for seed in _SEEDS:
        p = eng.instantiate(hyperbola_and_line.id, seed=seed).params
        seen_a_sign.add(p["a"] > 0)
        seen_q_sign.add(p["q"] > 0)
        seen_slopes.add(p["g_slope"])
    assert seen_a_sign == {True, False}
    assert seen_q_sign == {True, False}
    assert len(seen_slopes) >= 10  # the gradient is drawn first, so −1 doesn't crowd


# --- verifier round trip ----------------------------------------------------


def test_all_correct_scores_full_nine():
    eng = _eng()
    for seed in range(20):
        r = _rate(eng.instantiate(hyperbola_and_line.id, seed=seed))
        assert r.marks_awarded == 9 == r.marks_possible, seed


def test_a_wrong_answer_loses_only_its_mark():
    inst = _eng().instantiate(hyperbola_and_line.id, seed=3)
    p = inst.params
    assert _rate(inst, {"gh_y": p["gh_y"] + 1}).marks_awarded == 8
    # one k only: the ± is the mark
    one_k = frozenset([min(p["k_set"])])
    assert _rate(inst, {"k_set": one_k}).marks_awarded == 8
    # the asymptote included: x = −p is not in the set
    with_pole = sympy.Union(p["f_plus_g_set"], sympy.FiniteSet(-p["p"]))
    assert _rate(inst, {"f_plus_g_set": with_pole}).marks_awarded == 7


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(hyperbola_and_line.id, seed=seed)
        assert hyperbola_and_line_in_scope(inst) == []


def _fake(a, p, q, g=None, k_set=None, area=None):
    f = a / (_x + p) + q
    xa, yb = -sympy.Rational(a, q) - p, sympy.Rational(a, p) + q
    if g is None:
        g = yb / xa * _x - yb
    m = abs(sympy.diff(g, _x))
    if k_set is None:
        k_set = frozenset((xa - 2, xa + 2))
    if area is None:
        area = m * 2
    return types.SimpleNamespace(
        params={"f_expr": f, "g_expr": g, "k_set": k_set, "area": area}
    )


def test_predicate_accepts_the_source_construction():
    assert hyperbola_and_line_in_scope(_fake(-6, 2, -1)) == []


def test_predicate_rejects_a_curve_through_the_origin():
    assert hyperbola_and_line_in_scope(_fake(-6, 2, 3))  # A = B = O


def test_predicate_rejects_a_fractional_intercept():
    assert hyperbola_and_line_in_scope(_fake(-6, 2, -4))  # A = (−1/2; 0)


def test_predicate_rejects_g_off_A_and_B():
    assert hyperbola_and_line_in_scope(_fake(-6, 2, -1, g=_x / 2 + 3))


def test_predicate_rejects_g_parallel_to_h():
    assert hyperbola_and_line_in_scope(_fake(-6, 2, -1, g=_x + 8))


def test_g_meeting_h_at_A_is_kept_and_the_memo_says_so():
    # a coincidence, not an ill-posed question: in scope, drawn, and named in the memo
    from content.problems.hyperbola_and_line import _BY_SLOPE, analyse
    from worksheets.templates.functions import template_hyperbola_and_line

    assert hyperbola_and_line_in_scope(_fake(9, 3, 3)) == []  # g = −x − 6 meets h at A
    assert (9, 3, 3) in _BY_SLOPE[-1]
    eng = _eng()
    at_a = [
        p
        for p in (eng.instantiate(hyperbola_and_line.id, seed=s).params for s in _SEEDS)
        if (p["gh_x"], p["gh_y"]) == (p["a_x"], 0)
    ]
    assert at_a  # reached by the seeds, not only constructible
    memo = template_hyperbola_and_line(at_a[0]).subparts[4].memo_steps
    assert any("This is A" in step for step in memo)
    other = analyse(-6, 2, -1)
    assert (other["gh_x"], other["gh_y"]) != (other["a_x"], 0)


def test_predicate_rejects_a_k_pair_off_its_area():
    assert hyperbola_and_line_in_scope(_fake(-6, 2, -1, area=5))


# --- template + registration ------------------------------------------------


def test_template_builds_seven_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.functions import template_hyperbola_and_line

    p = _eng().instantiate(hyperbola_and_line.id, seed=2).params
    for detail in ("full", "short"):
        card = template_hyperbola_and_line(p, detail=detail)
        assert len(card.subparts) == 7
        assert card.graph_svg  # the shared drawing
        assert all(sp.memo_steps for sp in card.subparts)
    full = template_hyperbola_and_line(p)
    assert sum(sp.auto_marks for sp in full.subparts) == 9
    assert sum(sp.marks for sp in full.subparts) == 16
    assert hyperbola_and_line.id in PROBLEMS


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.hyperbola_and_line import model

    return model(_eng().instantiate(hyperbola_and_line.id, seed=seed).params)


def test_model_answers_match_an_independent_solve():
    for seed in range(60):
        p = _eng().instantiate(hyperbola_and_line.id, seed=seed).params
        answers = _model(seed).answers()
        assert set(answers) == set(_KEYS)
        indep = _independent(p["f_expr"], p["g_expr"], p["area"])
        for key in _KEYS:
            got, want = answers[key], indep[key]
            if isinstance(want, (sympy.Set, frozenset)):
                assert got == want, (seed, key, got, want)
            else:
                assert sympy.simplify(sympy.sympify(got) - want) == 0, (seed, key)


def test_each_ask_answers_exactly_its_tagged_verifier_steps():
    tagged = {}
    for step in hyperbola_and_line.verifier_spec:
        tagged.setdefault(step["part"], []).append(step["param_key"])
    assert {a.key: list(a.answers) for a in _model(1).asks} == tagged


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
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in range(300):
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name, got[name], value)


def test_a_wrong_A_is_followed_through_to_the_two_k():
    # numbers only: A one unit right, then k = x_A ± d worked from it honestly
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import check

    p = _eng().instantiate(hyperbola_and_line.id, seed=3).params
    xa, d = p["a_x"] + 1, p["d"]
    typed = {"a_x": xa, "g_slope": p["g_slope"], "d": d}
    typed["k_set"] = frozenset((xa - d, xa + d))
    status = {v.name: v.status for v in check(_model(3), OPS, typed)}
    assert status["a_x"] == "wrong"
    assert status["g_slope"] == status["d"] == "correct"
    assert status["k_set"] == "follow_through"


def test_a_wrong_h_is_followed_through_to_where_g_meets_it():
    # numbers only: h's constant one too big, then g = h solved honestly
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import check

    p = _eng().instantiate(hyperbola_and_line.id, seed=5).params
    h = _x + p["t"] + 1
    (gx,) = sympy.solve(p["g_expr"] - h, _x)
    typed = {"h_expr": h, "gh_x": gx, "gh_y": h.subs(_x, gx)}
    status = {v.name: v.status for v in check(_model(5), OPS, typed)}
    assert status["h_expr"] == "wrong"
    assert status["gh_x"] == status["gh_y"] == "follow_through"


def test_a_wrong_A_is_followed_through_to_the_region():
    # numbers only: A half a unit right, which keeps it between the same
    # neighbours (0 and the asymptote are whole), so reading the graph from it
    # gives the true region with that one end moved
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import check

    for seed in range(20):
        p = _eng().instantiate(hyperbola_and_line.id, seed=seed).params
        xa = sympy.Integer(p["a_x"])
        typed_xa = xa + sympy.Rational(1, 2)
        region = p["f_plus_g_set"].xreplace({xa: typed_xa})
        typed = {"a_x": typed_xa, "f_plus_g_set": region}
        status = {v.name: v.status for v in check(_model(seed), OPS, typed)}
        assert status["a_x"] == "wrong", seed
        assert status["f_plus_g_set"] == "follow_through", (seed, region)


# --- the route's steps decide well-posedness ------------------------------------
#
# analyse() is a hand-written well-posedness check. The same verdict should come
# from the steps alone: replay the model on a raw (a, p, q) and reject it if a move
# raises or gives a non-finite value (the maths), or if the replayed answers are not
# whole or do not fit the graph (the route's own choices). A band of a runs in the
# suite; PIT_FULL_SWEEP=1 runs the whole range.

_BAND = range(-12, 13)


class _Unset(dict):
    """Params with only the givens filled: a move's stored results are never read
    by replay, so any placeholder stands in for them."""

    def __missing__(self, key):
        return sympy.Integer(0)


def _non_finite(v) -> bool:
    return isinstance(v, sympy.Basic) and v.has(sympy.zoo, sympy.nan, sympy.oo)


def _replay_accepts(a: int, p: int, q: int) -> bool:
    from content.problems.hyperbola_and_line import LIMIT, model
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import replay

    f = {"a": a, "m": -p, "q": q}
    try:
        # the construction: A and B by the moves, then g with −g through them
        (xa,) = OPS["solve_zero"](f=f)
        (yb,) = OPS["substitute"](f=f, x=0)
        if _non_finite(xa) or _non_finite(yb):
            return False
        m = sympy.Rational(yb) / xa
        if _non_finite(m):
            return False
        params = _Unset(a=a, p=p, q=q, g_expr=m * _x - yb, area=1)
        got = replay(model(params), OPS)
    except (ZeroDivisionError, ValueError):
        return False
    if any(_non_finite(v) for v in got.values() if not isinstance(v, sympy.Set)):
        return False
    ends = [got["a_x"], got["b_y"], got["gh_x"], got["gh_y"]]
    return all(v.is_integer for v in ends) and max(map(abs, ends)) <= LIMIT


def _a_values():
    import os

    from content.problems.hyperbola_and_line import _A_RANGE

    if os.environ.get("PIT_FULL_SWEEP") == "1":
        return [a for a in _A_RANGE if a != 0]  # a ≠ 0 is the scene's own
    return [a for a in _BAND if a != 0]


@pytest.mark.parametrize("a", _a_values())
def test_replaying_the_steps_accepts_exactly_what_analyse_accepts(a):
    from content.problems.hyperbola_and_line import _PQ_RANGE, analyse

    for p in _PQ_RANGE:
        for q in _PQ_RANGE:
            want = analyse(a, p, q) is not None
            assert _replay_accepts(a, p, q) == want, (a, p, q, want)
