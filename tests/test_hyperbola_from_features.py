"""
Functions & Graphs — ``hyperbola_from_features`` (2024 Nov P1 Q5's shape).

The stem gives an excluded x, an axis of symmetry and a y-intercept; the student
finds p, q and a, then where f has the sign opposite to q. Nothing the generator
stores is trusted: the stem facts are checked against the f built from a, p, q, and
the stored interval is checked by sampling f's sign on either side of each end.
Each transformation the 5.5 memo accepts is read off the card and applied to f:
it must keep both asymptotes and give h′ the sign the card asks for. The F1
predicate is exercised both ways — every draw is in scope, and each tampered
instance is rejected.
"""

import re
import types
from fractions import Fraction

import sympy

from content.problems.hyperbola_from_features import hyperbola_from_features
from content.scope.hyperbola_from_features import hyperbola_from_features_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_x = sympy.Symbol("x")
_KEYS = ["p", "q", "a", "solution_set"]
_ID = hyperbola_from_features.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: hyperbola_from_features}))


def _draws(seeds):
    eng = _eng()
    return [eng.instantiate(_ID, seed=s).params for s in seeds]


def _f(p):
    return sympy.Rational(p["a"]) / (_x + p["p"]) + p["q"]


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


# --- the stem states true facts about f ---------------------------------------


def test_the_stem_facts_hold_for_f():
    for p in _draws(range(200)):
        f = _f(p)
        k = p["excluded_x"]
        assert sympy.denom(sympy.together(f)).subs(_x, k) == 0  # f undefined at k
        assert f.subs(_x, 0) == p["y_intercept"]
        # the axis passes through the asymptotes' meet (−p; q)
        slope = 1 if p["line"] == "rising" else -1
        assert p["q"] == slope * -p["p"] + p["line_const"]
        assert isinstance(p["y_intercept"], int)


def test_f_has_the_asked_sign_exactly_on_the_stored_interval():
    for p in _draws(range(200)):
        f = _f(p)
        s = p["solution_set"]
        want = (lambda v: v <= 0) if p["ask"] == "le" else (lambda v: v >= 0)
        lo, hi = s.start, s.end
        eps = sympy.Rational(1, 1000)
        inside = [lo + eps, (lo + hi) / 2, hi - eps]
        outside = [lo - eps, lo - 5, hi + eps, hi + 5]
        closed_end = lo if not s.left_open else hi
        assert all(bool(want(f.subs(_x, v))) for v in inside), p["variant"]
        assert all(not want(f.subs(_x, v)) for v in outside), p["variant"]
        assert f.subs(_x, closed_end) == 0  # closed at C, open at the asymptote
        assert -p["p"] in (lo, hi) and -p["p"] not in s


# --- variety --------------------------------------------------------------------


def test_draws_exercise_variety():
    draws = _draws(range(400))
    fractional = sum(1 for p in draws if sympy.Rational(p["c_x"]).q != 1)
    assert 150 <= fractional <= 250  # agreed: a fractional C about half the time
    assert {p["a"] > 0 for p in draws} == {True, False}
    assert {p["q"] > 0 for p in draws} == {True, False}
    assert {p["line"] for p in draws} == {"rising", "falling"}
    assert {p["solution_set"].left_open for p in draws} == {True, False}
    assert len({p["variant"] for p in draws}) >= 300


def test_the_fraction_has_a_denominator_of_at_most_four():
    for p in _draws(range(400)):
        assert Fraction(str(p["c_x"])).denominator <= 4


# --- F1 predicate -------------------------------------------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in range(300):
        inst = eng.instantiate(_ID, seed=seed)
        assert hyperbola_from_features_in_scope(inst) == [], seed


def _tampered(seed, **changes):
    p = dict(_eng().instantiate(_ID, seed=seed).params)
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_rejects_a_wrong_interval():
    p = _draws([3])[0]
    s = p["solution_set"]
    flipped = sympy.Interval(s.start, s.end, not s.left_open, not s.right_open)
    assert hyperbola_from_features_in_scope(_tampered(3, solution_set=flipped))


def test_predicate_rejects_an_a_the_intercept_does_not_give():
    p = _draws([3])[0]
    assert hyperbola_from_features_in_scope(_tampered(3, a=p["a"] + p["p"]))


def test_predicate_rejects_the_ask_that_gives_two_rays():
    p = _draws([3])[0]
    other = "ge" if p["ask"] == "le" else "le"
    reasons = hyperbola_from_features_in_scope(_tampered(3, ask=other))
    assert any("not one bounded interval" in r for r in reasons)


# --- grading and the compound card ------------------------------------------------


def test_all_four_correct_scores_full():
    inst = _eng().instantiate(_ID, seed=5)
    r = _rate(inst, *[inst.params[k] for k in _KEYS])
    assert r.is_correct and r.marks_awarded == 5


def test_a_wrong_a_drops_one_mark():
    inst = _eng().instantiate(_ID, seed=5)
    ans = [inst.params[k] for k in _KEYS]
    ans[2] += 1
    r = _rate(inst, *ans)
    assert r.marks_awarded == 4 and not r.is_correct


def test_a_closed_asymptote_end_loses_the_set_marks():
    inst = _eng().instantiate(_ID, seed=5)
    ans = [inst.params[k] for k in _KEYS]
    s = ans[3]
    ans[3] = sympy.Interval(s.start, s.end)
    assert _rate(inst, *ans).marks_awarded == 3


def test_the_card_has_five_parts_priced_as_the_paper():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.functions import template_hyperbola_from_features

    p = _draws([5])[0]
    for detail in ("full", "short"):
        card = template_hyperbola_from_features(p, detail=detail)
        assert card.subparts is not None and not card.graph_svg
        assert [sp.suffix for sp in card.subparts] == ["1", "2", "3", "4", "5"]
        assert [sp.marks for sp in card.subparts] == [1, 2, 2, 3, 2]
        assert [sp.auto_marks for sp in card.subparts] == [1, 1, 1, 2, 0]
        assert all(sp.memo_steps for sp in card.subparts)
    assert _ID in PROBLEMS


# --- the problem model ---------------------------------------------------------


def _independent(p):
    """p, q, a and the region solved from the stem's facts alone, by SymPy."""
    a, q = sympy.symbols("a q")
    pp = -p["excluded_x"]  # x + p = 0 at the excluded x
    slope = 1 if p["line"] == "rising" else -1
    (qq,) = sympy.solve(q - (slope * -pp + p["line_const"]), q)  # M on the axis
    (aa,) = sympy.solve(a / pp + qq - p["y_intercept"], a)  # f(0) = y-intercept
    f = aa / (_x + pp) + qq
    rel = f <= 0 if qq > 0 else f >= 0
    region = sympy.solve_univariate_inequality(rel, _x, relational=False)
    return {"p": pp, "q": qq, "a": aa, "solution_set": region}


def test_model_answers_match_an_independent_solve():
    from content.problems.hyperbola_from_features import model

    for seed, p in enumerate(_draws(range(150))):
        answers = model(p).answers()
        assert set(answers) == set(_KEYS)
        indep = _independent(p)
        for key in _KEYS:
            assert answers[key] == indep[key], (seed, key, answers[key], indep[key])


def test_each_ask_answers_exactly_its_tagged_verifier_steps():
    from content.problems.hyperbola_from_features import model

    tagged = {}
    for step in hyperbola_from_features.verifier_spec:
        tagged.setdefault(step["part"], []).append(step["param_key"])
    asks = model(_draws([1])[0]).asks
    assert {a.key: list(a.answers) for a in asks} == tagged


def test_every_named_move_input_resolves():
    from content.problems.hyperbola_from_features import model

    for seed, p in enumerate(_draws(range(40))):
        m = model(p)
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
    from content.problems.hyperbola_from_features import model
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import replay, same

    for seed, p in enumerate(_draws(range(400))):
        m = model(p)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name, got[name], value)


def test_a_wrong_q_is_followed_through_to_a_and_the_region():
    # numbers only: q doubled (same sign, never 0), then a, the x-intercept and the
    # region worked honestly from it; only q is wrong
    from content.problems.hyperbola_from_features import model
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import check

    for p in _draws(range(100)):
        q2 = 2 * p["q"]
        a2 = p["p"] * (p["y_intercept"] - q2)  # f(0) = a/p + q
        if a2 != 0:
            break
    k = p["excluded_x"]
    cx2 = k - sympy.Rational(a2, q2)
    region = sympy.Interval.Ropen(cx2, k) if cx2 < k else sympy.Interval.Lopen(k, cx2)
    m = model(p)
    typed = {"p": p["p"], "q": q2, "a": a2, "c_x": cx2, "solution_set": region}
    status = {v.name: v.status for v in check(m, OPS, typed)}
    assert status["p"] == "correct" and status["q"] == "wrong"
    for name in ("a", "c_x", "solution_set"):
        assert status[name] == "follow_through", name
    assert status["f"] == "missing"  # written in the memo, not asked for


# --- 5.5: a transformation that turns f the other way -----------------------------


def _moves(memo: str):
    """The memo's accepted moves, read off its text, as maps on f."""
    num = r"(-?\d+)"
    x_line = re.search(r"in the line \} x = " + num, memo)
    y_line = re.search(r"in the line \} y = " + num, memo)
    y_axis = re.search(r"y\\text\{-axis, then translate it (\d+) units? (\w+)", memo)
    x_axis = re.search(r"x\\text\{-axis, then translate it (\d+) units? (\w+)", memo)
    k, c = int(x_line[1]), int(y_line[1])
    dx = int(y_axis[1]) * (1 if y_axis[2] == "right" else -1)
    dy = int(x_axis[1]) * (1 if x_axis[2] == "up" else -1)
    return [
        lambda f: f.subs(_x, 2 * k - _x),
        lambda f: 2 * c - f,
        lambda f: f.subs(_x, -(_x - dx)),
        lambda f: -f + dy,
    ]


def test_every_accepted_transformation_keeps_the_asymptotes_and_turns_f():
    from worksheets.templates.functions import template_hyperbola_from_features

    for p in _draws(range(150)):
        part = template_hyperbola_from_features(p).subparts[4]
        memo = " ".join(part.memo_steps)
        negative = "is negative" in part.instruction
        assert negative != ("is positive" in part.instruction)
        f = _f(p)
        k, q = -p["p"], p["q"]
        for move in _moves(memo):
            h = sympy.simplify(move(f))
            assert sympy.simplify(sympy.limit(h, _x, sympy.oo) - q) == 0, memo
            assert sympy.denom(sympy.together(h)).subs(_x, k) == 0, memo
            dh = sympy.diff(h, _x).subs(_x, k + sympy.Rational(1, 2))
            assert (dh < 0) == negative and dh != 0, (p["variant"], memo)
