"""
Functions & Graphs — ``hyperbola_properties`` (the shared-stem compound, NSC Q4).

The generator's arithmetic is never trusted: each instance is re-derived from the
*presented* equation ``f(x) = a/(x - m) + q`` with independent SymPy — asymptotes by
limit/denominator, the intercepts by substitution, the 4.4 region (``f ≤ 0``, or
``f ≥ 0`` when ``q < 0``) by ``solveset``, and the closest point A by minimising the
real distance to M — then the eight answer values are round-tripped through the
verifier. The F1 predicate is exercised both ways: every draw is in scope, and each
out-of-scope construction is individually rejected.
"""

import types

import sympy

from content.problems.hyperbola_properties import hyperbola_properties
from content.scope.hyperbola_properties import hyperbola_properties_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_x = sympy.Symbol("x")
_KEYS = ["m_x", "m_y", "d_y", "t", "solution_set", "a_x", "a_y", "aa_prime"]


def _eng():
    return Engine(
        registry=InMemoryRegistry({hyperbola_properties.id: hyperbola_properties})
    )


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def _f_of(p):
    """The presented function f(x) = a/(x - m) + q, m = -p — built from a, p, q only."""
    return sympy.Rational(p["a"]) / (_x - (-p["p"])) + p["q"]


def _independent(p) -> dict:
    """Re-solve all eight answers from the presented equation, from scratch."""
    m = -p["p"]
    f = _f_of(p)
    d_y = f.subs(_x, 0)
    sol = sympy.solveset(f <= 0 if p["q"] > 0 else f >= 0, _x, sympy.S.Reals)
    # closest point to M(m, q): minimise the real distance², take the upper branch
    dist2 = (_x - m) ** 2 + (f - p["q"]) ** 2
    crit = sympy.solveset(sympy.diff(dist2, _x), _x, sympy.S.Reals)
    upper = sorted(float(c) for c in crit if float(c) > m)
    ax = int(round(upper[0]))
    ay = int(f.subs(_x, ax))
    return {
        "m_x": m,
        "m_y": p["q"],
        "d_y": d_y,
        "t": p["q"] + p["p"],
        "solution_set": sol,
        "a_x": ax,
        "a_y": ay,
        "aa_prime": 2 * abs(ax),
    }


# --- generator correctness (independently re-derived) -----------------------


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in range(120):
        p = eng.instantiate(hyperbola_properties.id, seed=seed).params
        indep = _independent(p)
        for key in _KEYS:
            assert sympy.sympify(p[key]) == sympy.sympify(indep[key]), (seed, key)


def test_solution_set_is_a_nonempty_half_open_interval():
    # closed at the intercept C, open at the asymptote m: [C, m) or (m, C]
    eng = _eng()
    for seed in range(120):
        p = eng.instantiate(hyperbola_properties.id, seed=seed).params
        sol = p["solution_set"]
        assert isinstance(sol, sympy.Interval)
        assert not sol.is_empty
        if p["q"] > 0:
            assert (sol.left, sol.right) == (p["c_x"], p["m_x"])
            assert not sol.left_open and sol.right_open
        else:
            assert (sol.left, sol.right) == (p["m_x"], p["c_x"])
            assert sol.left_open and not sol.right_open


def test_the_inequality_asked_is_the_one_whose_region_is_an_interval():
    from worksheets.templates.functions import template_hyperbola_properties

    eng = _eng()
    for seed in range(120):
        p = eng.instantiate(hyperbola_properties.id, seed=seed).params
        ask = template_hyperbola_properties(p).subparts[3].instruction
        assert (r"f(x) \le 0" if p["q"] > 0 else r"f(x) \ge 0") in ask, (seed, ask)


def test_A_is_a_lattice_point_off_the_y_axis():
    eng = _eng()
    for seed in range(120):
        p = eng.instantiate(hyperbola_properties.id, seed=seed).params
        assert int(p["a_x"]) == p["a_x"] and int(p["a_y"]) == p["a_y"]
        assert p["a_x"] != 0  # else AA' = 0 and A collides with D
        assert p["aa_prime"] == 2 * abs(p["a_x"]) > 0


def test_diagram_window_holds_every_named_point():
    # M, C, D and A are marked on the stem diagram; one outside the window is
    # clipped away, so the question refers to a point the student cannot see
    from content.problems.hyperbola_properties import model
    from worksheets.templates.functions import (
        _hyperbola_props_scene,
        _hyperbola_values,
    )

    eng = _eng()
    for seed in range(120):
        p = eng.instantiate(hyperbola_properties.id, seed=seed).params
        s = _hyperbola_props_scene(_hyperbola_values(model(p)))
        named = {
            "M": (p["m_x"], p["m_y"]),
            "C": (p["c_x"], 0),
            "D": (0, p["d_y"]),
            "A": (p["a_x"], p["a_y"]),
        }
        for name, (x, y) in named.items():
            assert s.x_min < x < s.x_max and s.y_min < y < s.y_max, (seed, name)


def test_draws_exercise_variety():
    # the asymptote y = q once sat at q = 1 on more than half the papers
    import collections

    eng = _eng()
    draws = [
        eng.instantiate(hyperbola_properties.id, seed=s).params for s in range(300)
    ]
    assert {p["a"] for p in draws} == {1, 4, 9, 16, 25, 36}
    assert {p["p"] > 0 for p in draws} == {True, False}
    assert {p["q"] > 0 for p in draws} == {True, False}
    commonest_q = collections.Counter(p["q"] for p in draws).most_common(1)[0][1]
    assert commonest_q < 0.2 * len(draws)
    assert len({(p["m_x"], p["m_y"]) for p in draws}) > 60


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in range(120):
        inst = eng.instantiate(hyperbola_properties.id, seed=seed)
        assert hyperbola_properties_in_scope(inst) == []


def _fake(a, p, q):
    return types.SimpleNamespace(params={"a": a, "p": p, "q": q})


def test_predicate_rejects_non_square_a():
    assert hyperbola_properties_in_scope(_fake(3, -3, 1))  # 3 not a square


def test_predicate_rejects_zero_q():
    assert hyperbola_properties_in_scope(_fake(4, -3, 0))  # no x-intercept


def test_predicate_accepts_negative_q():
    assert hyperbola_properties_in_scope(_fake(4, -3, -1)) == []  # f ≥ 0 on (3, 7]


def test_predicate_rejects_A_on_the_x_axis():
    assert hyperbola_properties_in_scope(_fake(4, -3, -2))  # A_y = -2 + 2 = 0 → A = C


def test_predicate_rejects_q_not_dividing_a():
    assert hyperbola_properties_in_scope(_fake(4, -3, 3))  # 3 ∤ 4 → non-integer C


def test_predicate_rejects_M_on_y_axis():
    assert hyperbola_properties_in_scope(_fake(4, 0, 2))  # p = 0


def test_predicate_rejects_A_on_y_axis():
    # A_x = -p + √a = -2 + 2 = 0 → AA' = 0, A = D
    assert hyperbola_properties_in_scope(_fake(4, 2, 1))


# --- verifier round-trips ---------------------------------------------------


def test_all_eight_correct_scores_full():
    inst = _eng().instantiate(hyperbola_properties.id, seed=1)
    p = inst.params
    r = _rate(inst, *[p[k] for k in _KEYS])
    assert r.is_correct and r.marks_awarded == 9


def test_wrong_one_coordinate_of_A_drops_one_mark():
    inst = _eng().instantiate(hyperbola_properties.id, seed=1)
    p = inst.params
    ans = [p[k] for k in _KEYS]
    ans[_KEYS.index("a_y")] = p["a_y"] + 1  # A_y wrong, everything else right
    r = _rate(inst, *ans)
    assert r.marks_awarded == 8 and not r.is_correct


def test_wrong_interval_openness_loses_the_set_marks():
    inst = _eng().instantiate(hyperbola_properties.id, seed=1)
    p = inst.params
    ans = [p[k] for k in _KEYS]
    closed = sympy.Interval(p["solution_set"].left, p["solution_set"].right)  # [C, m]
    ans[_KEYS.index("solution_set")] = closed
    r = _rate(inst, *ans)
    assert r.marks_awarded == 7 and not r.is_correct  # lost the 2 set marks


def test_all_wrong_scores_zero():
    inst = _eng().instantiate(hyperbola_properties.id, seed=1)
    bogus = [999, 999, 999, 999, sympy.Interval(-100, -99), 999, 999, 999]
    assert _rate(inst, *bogus).marks_awarded == 0


# --- compound template + registration ---------------------------------------


def test_template_builds_six_subparts_with_a_shared_diagram():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.functions import template_hyperbola_properties

    p = _eng().instantiate(hyperbola_properties.id, seed=7).params
    for detail in ("full", "short"):
        card = template_hyperbola_properties(p, detail=detail)
        assert card.graph_svg and card.subparts is not None
        assert [sp.suffix for sp in card.subparts] == ["1", "2", "3", "4", "5", "6"]
        # every sub-part has a memo (full = fuller than short) and a legal auto split
        for sp in card.subparts:
            assert sp.memo_steps and 0 <= sp.auto_marks <= sp.marks
        assert sum(sp.marks for sp in card.subparts) == 15
        assert sum(sp.auto_marks for sp in card.subparts) == 9  # canonical total
    # registered as a worksheet entry so the paper layer can resolve it
    assert hyperbola_properties.id in PROBLEMS


def test_printed_h_is_f_of_minus_x():
    # 4.6 is graded as AA' = 2|A_x|, which holds only if the printed h is f(-x);
    # -a/(x - m) + q (f's own denominator) is a reflection in an asymptote instead
    import re

    from worksheets.templates.functions import template_hyperbola_properties

    eng = _eng()
    for seed in range(60):
        p = eng.instantiate(hyperbola_properties.id, seed=seed).params
        text = template_hyperbola_properties(p).subparts[5].instruction
        m = re.search(
            r"h\(x\) = \\dfrac\{-(\d+)\}\{x ([+-]) (\d+)\} ([+-]) (\d+)", text
        )
        assert m, text
        num, k, q = int(m[1]), int(m[3]), int(m[5]) * (1 if m[4] == "+" else -1)
        h = -sympy.Integer(num) / (_x + (k if m[2] == "+" else -k)) + q
        assert sympy.simplify(h - _f_of(p).subs(_x, -_x)) == 0, (seed, text)


# --- the problem model ------------------------------------------------------


def test_model_answers_match_an_independent_solve():
    from content.problems.hyperbola_properties import model

    eng = _eng()
    for seed in range(120):
        p = eng.instantiate(hyperbola_properties.id, seed=seed).params
        answers = model(p).answers()
        assert set(answers) == set(_KEYS)
        indep = _independent(p)
        for key in _KEYS:
            assert sympy.sympify(answers[key]) == sympy.sympify(indep[key]), (seed, key)


def test_each_ask_answers_exactly_its_tagged_verifier_steps():
    from content.problems.hyperbola_properties import model

    p = _eng().instantiate(hyperbola_properties.id, seed=1).params
    tagged = {}
    for step in hyperbola_properties.verifier_spec:
        tagged.setdefault(step["part"], []).append(step["param_key"])
    asks = model(p).asks
    assert {a.key: list(a.answers) for a in asks} == tagged


def test_every_named_move_input_resolves():
    # a string input names a given, a named point or an earlier result; nothing a
    # representation would have to guess at
    from content.problems.hyperbola_properties import model

    eng = _eng()
    for seed in range(40):
        m = model(eng.instantiate(hyperbola_properties.id, seed=seed).params)
        known = set(m.givens) | set(m.givens["points"])
        for ask in m.asks:
            known |= set(ask.givens)
            for move in ask.moves:
                for value in move.inputs.values():
                    names = value if isinstance(value, tuple) else (value,)
                    for name in names:
                        if isinstance(name, str):
                            assert name in known, (seed, ask.key, move.op, name)
                known |= set(move.results)


def test_model_h_is_f_of_minus_x():
    from content.problems.hyperbola_properties import model

    eng = _eng()
    for seed in range(60):
        p = eng.instantiate(hyperbola_properties.id, seed=seed).params
        h = model(p).ask("AA'").givens["h"]
        h_expr = sympy.Integer(h["a"]) / (_x - h["m"]) + h["q"]
        assert sympy.simplify(h_expr - _f_of(p).subs(_x, -_x)) == 0, seed


def test_model_lookups_fail_loudly():
    import pytest

    from content.problems.hyperbola_properties import model
    from problem_instantiation_tool.model import ModelLookupError

    m = model(_eng().instantiate(hyperbola_properties.id, seed=1).params)
    with pytest.raises(ModelLookupError):
        m.ask("Z")
    with pytest.raises(ModelLookupError):
        m.ask("A").result("d_y")  # D's result, not A's


def test_replaying_the_ops_gives_every_stored_result():
    # the ops and the generator are two accounts of the same maths; follow-through
    # marking re-runs the ops, so they must agree on every result of every draw
    from content.problems import hyperbola_properties as hp
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import replay, same

    for draw in hp._DRAWS:
        params = hp._gen(types.SimpleNamespace(choice=lambda seq, d=draw: d))
        m = hp.model(params)
        got = replay(m, OPS)
        stored = m.results()
        assert set(got) == set(stored)
        for name, value in stored.items():
            assert same(got[name], value), (draw, name, got[name], value)


def test_identify_rejects_an_h_that_is_not_f_of_minus_x():
    import pytest

    from content.steps.hyperbola import OPS, UnknownTransformationError

    f = {"a": 4, "m": 3, "q": 1}
    with pytest.raises(UnknownTransformationError):
        OPS["identify_transformation"](f=f, h={"a": -4, "m": 3, "q": 1})


# --- checking with follow-through -------------------------------------------


def _check(seed, **changes):
    from content.problems.hyperbola_properties import model
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import check

    m = model(_eng().instantiate(hyperbola_properties.id, seed=seed).params)
    submitted = {**m.results(), **changes}
    return m, {v.name: v.status for v in check(m, OPS, submitted)}


def test_every_right_value_is_correct():
    for seed in range(20):
        _, status = _check(seed)
        assert set(status.values()) == {"correct"}, seed


def test_a_wrong_M_is_followed_through_to_t_A_and_AA():
    # numbers only: the vertical asymptote misread one unit right, and every later
    # value worked honestly from it; only the misreading is wrong
    p = _eng().instantiate(hyperbola_properties.id, seed=3).params
    mx, my = p["m_x"] + 1, p["m_y"]
    r = p["sqrt_a"]
    ax, ay = mx + r, my + r
    _, status = _check(
        3,
        x_asymptote=mx,
        m_x=mx,
        t=my - mx,
        a_x=ax,
        a_y=ay,
        a_prime=(-ax, ay),
        aa_prime=2 * abs(ax),
    )
    assert status["x_asymptote"] == "wrong"
    for name in ("m_x", "t", "a_x", "a_prime", "aa_prime"):
        assert status[name] == "follow_through", name
    assert status["a_y"] == "correct"  # M's y was right, so A's y is too
    assert status["d_y"] == "correct"  # D never read M


def test_a_wrong_value_that_follows_nothing_is_wrong():
    _, status = _check(3, t=999)
    assert status["t"] == "wrong"


def test_unsubmitted_results_are_missing_and_later_moves_read_the_model():
    from content.problems.hyperbola_properties import model
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import check

    m = model(_eng().instantiate(hyperbola_properties.id, seed=3).params)
    verdicts = check(m, OPS, {"t": m.ask("t").result("t")})
    status = {v.name: v.status for v in verdicts}
    assert status.pop("t") == "correct"
    assert set(status.values()) == {"missing"}


def test_a_step_left_blank_carries_an_earlier_mistake_forward():
    # numbers only: the asymptote misread one unit right, M not written down, and
    # A worked from the misread asymptote; the blank M takes the student's value,
    # so A still follows through
    from content.problems.hyperbola_properties import model
    from content.steps.hyperbola import OPS
    from problem_instantiation_tool.model import check

    p = _eng().instantiate(hyperbola_properties.id, seed=3).params
    m = model(p)
    mx, my, r = p["m_x"] + 1, p["m_y"], p["sqrt_a"]
    typed = {"x_asymptote": mx, "y_asymptote": my, "u": r}
    typed |= {"a_x": mx + r, "a_y": my + r}
    status = {v.name: v.status for v in check(m, OPS, typed)}
    assert status["x_asymptote"] == "wrong"
    assert status["m_x"] == status["m_y"] == "missing"
    assert status["a_x"] == "follow_through" and status["a_y"] == "correct"


def test_an_unknown_transformation_cannot_be_followed_through():
    _, status = _check(3, transformation="translate_left")
    assert status["transformation"] == "wrong"
    assert status["a_prime"] == "correct"  # still checked against the model
