"""
``quad_pattern_show`` (2023 November P1 2.2): three show-thats on a quadratic
pattern given by T₁ and its first two first differences.

The generator's answers are never trusted: ``_solve`` walks the terms out from
what the stem prints, fits a, b and c by solving three equations, and finds the
derivative's boundary by solving it, not by −b/2a. Every mark is round-tripped
through the verifier, and the F1 predicate is exercised both ways. Source numbers
only.
"""

import types
from collections import defaultdict

import pytest
import sympy

from content.problems.quad_pattern_show import quad_pattern_show
from content.scope.quad_pattern_show import quad_pattern_show_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_ID = quad_pattern_show.id
_KEYS = [s["param_key"] for s in quad_pattern_show.verifier_spec]
_SEEDS = range(200)
_n = sympy.Symbol("n")


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: quad_pattern_show}))


def _solve(t1, f1, f2, p) -> dict:
    """Every result from the printed stem, term by term."""
    diffs = [f1 + j * (f2 - f1) for j in range(p)]
    terms = [t1]
    for d in diffs:
        terms.append(terms[-1] + d)
    a, b, c = sympy.symbols("a b c")
    fit = sympy.solve(
        [a * i**2 + b * i + c - terms[i - 1] for i in (1, 2, 3)], [a, b, c]
    )
    general = fit[a] * _n**2 + fit[b] * _n + fit[c]
    slope = sympy.diff(general, _n)
    return {
        "f_last": diffs[p - 2],
        "T_p": terms[p - 1],
        "general": general,
        "dT": slope,
        "n_bound": sympy.solve(slope, _n)[0],
    }


def _printed(p):
    t1, f1 = p["t1"], p["f1"]
    return t1, f1, f1 + p["s_drawn"], p["p"]


def test_every_result_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        want = _solve(*_printed(p))
        for key in _KEYS:
            assert sympy.simplify(p[key] - want[key]) == 0, (seed, key)
        # the printed claims are the pattern's own
        assert p["claimed_T_p"] == want["T_p"], seed
        assert sympy.expand(p["claimed_general"] - want["general"]) == 0, seed


def _source(**changes):
    """The source's numbers as params, through the generator's own replay."""
    from content.problems import quad_pattern_show as mod
    from problem_instantiation_tool.model import ProblemModel, replay

    drawn = dict(
        t1=3,
        f1=9,
        s_drawn=12,
        p=5,
        claimed_T_p=111,
        claimed_general=6 * _n**2 - 9 * _n + 6,
    )
    drawn.update(changes)
    blank = ProblemModel("x", mod._givens(drawn), mod._asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, mod.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2023 November P1 Q2.2, numbers only: T1 = 3, differences 9 and 21; T5 = 111,
    # Tn = 6n² − 9n + 6, Tn' = 12n − 9 > 0 for n > 3/4
    got = _source()
    assert (got["f_last"], got["T_p"]) == (45, 111)
    assert (got["a"], got["b"], got["c"]) == (6, -9, 6)
    assert got["dT"] == 12 * _n - 9
    assert got["n_bound"] == sympy.Rational(3, 4)
    assert _solve(3, 9, 21, 5)["T_p"] == 111


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in range(400)]
    assert len({p["s_drawn"] for p in ps}) == 24
    assert {p["a"] > 0 for p in ps} == {True, False}  # rising and falling
    assert {isinstance(p["a"], int) for p in ps} == {True, False}  # halves too
    assert {p["n_bound"] < 0 for p in ps} == {True, False}
    assert len({p["p"] for p in ps}) == 5


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(_ID, seed=seed))
        assert r.marks_awarded == 3 == r.marks_possible, seed
    inst = eng.instantiate(_ID, seed=3)
    # the boundary taken as +b/2a: its sign flipped
    assert _rate(inst, {"n_bound": -inst.params["n_bound"]}).marks_awarded == 2


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert quad_pattern_show_in_scope(inst) == [], seed


def _in_scope(params):
    return quad_pattern_show_in_scope(types.SimpleNamespace(params=params))


def test_predicate_accepts_the_source_pattern():
    assert _in_scope(_source()) == []


def test_predicate_rejects_a_wrong_printed_term():
    assert any(
        "terms give 111" in r for r in _in_scope({**_source(), "claimed_T_p": 112})
    )


def test_predicate_rejects_a_wrong_printed_general_term():
    reasons = _in_scope({**_source(), "claimed_general": 6 * _n**2 - 9 * _n + 7})
    assert any("misses the pattern at n = 1" in r for r in reasons)


def test_predicate_rejects_a_pattern_that_turns():
    # numbers only: T1 = 3, differences −3 and 9: falls once, then rises
    general = 6 * _n**2 - 21 * _n + 18
    reasons = _in_scope(
        dict(t1=3, f1=-3, s_drawn=12, p=5, claimed_T_p=63, claimed_general=general)
    )
    assert any("not monotone" in r for r in reasons)


def test_predicate_rejects_a_rise_the_derivative_cannot_show():
    # numbers only: differences 3, 15, … rise from the start, but Tn' = 12n − 15
    # is negative at n = 1, so the memo's method does not show it
    general = 6 * _n**2 - 15 * _n + 12
    reasons = _in_scope(
        dict(t1=3, f1=3, s_drawn=12, p=5, claimed_T_p=87, claimed_general=general)
    )
    assert not any("not monotone" in r for r in reasons)
    assert any("derivative argument fails" in r for r in reasons)


def test_template_builds_three_parts():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.sequences import template_quad_pattern_show

    assert PROBLEMS[_ID].template is template_quad_pattern_show
    card = template_quad_pattern_show(_source())
    assert [(sp.part, sp.marks, sp.auto_marks) for sp in card.subparts] == [
        ("show_term", 2, 1),
        ("show_general", 3, 0),
        ("show_monotone", 3, 2),
    ]
    assert "$T_1 = 3$" in card.instruction and "= 21$" in card.instruction
    assert card.subparts[0].memo_steps[-1] == "T_{5} = 3 + 9 + 21 + 33 + 45 = 111"
    assert "6 n^{2} - 9 n + 6" in card.subparts[1].instruction
    assert "increasing" in card.subparts[2].instruction
    falling = template_quad_pattern_show(
        _source(
            t1=3,
            f1=-9,
            s_drawn=-12,
            claimed_T_p=3 - 9 - 21 - 33 - 45,
            claimed_general=-6 * _n**2 + 9 * _n,
        )
    )
    assert "decreasing" in falling.subparts[2].instruction
    assert falling.subparts[2].memo_steps[0].endswith("< 0")


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.quad_pattern_show import model

    return model(_eng().instantiate(_ID, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {"show_general": []}
    for s in quad_pattern_show.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == ["show_term", "show_general", "show_monotone"]
    for a in m.asks:
        assert list(a.answers) == by_part[a.key], a.key


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.quad_pattern_show import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_a_wrong_derivative_is_followed_through_to_its_boundary():
    # numbers only: Tn' taken as an + b (the 2 dropped); its zero worked honestly
    # earns follow-through
    from content.problems.quad_pattern_show import OPS
    from problem_instantiation_tool.model import check

    for seed in range(30):
        m = _model(seed)
        ans = m.answers()
        a = m.ask("show_general").result("a")
        b = m.ask("show_general").result("b")
        if b == 0:  # the dropped 2 leaves the boundary at 0, right by accident
            continue
        typed = {"dT": a * _n + b, "n_bound": -b / sympy.sympify(a)}
        verdicts = [v for v in check(m, OPS, typed) if v.ask == "show_monotone"]
        status = {v.name: v.status for v in verdicts}
        assert status == {"dT": "wrong", "n_bound": "follow_through"}, (seed, ans)


def test_a_non_linear_derivative_raises():
    from content.steps.sequences import NotLinearError, boundary_n

    with pytest.raises(NotLinearError):
        boundary_n(_n**2 - 4)
