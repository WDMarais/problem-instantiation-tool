"""
``quad_pattern_from_differences`` (2024 November P1 2.2): a quadratic pattern
printed only through its first differences, asked for the term before a far term
and then for its general term.

The generator's answers are never trusted: ``_solve`` builds the pattern from
what the card prints by walking the first differences one term at a time, then
fits the general term by solving three equations for a, b and c. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Source numbers only.
"""

import types
from collections import defaultdict

import sympy

from content.problems.quad_pattern_from_differences import (
    quad_pattern_from_differences,
)
from content.scope.quad_pattern_from_differences import (
    quad_pattern_from_differences_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_ID = quad_pattern_from_differences.id
_KEYS = [s["param_key"] for s in quad_pattern_from_differences.verifier_spec]
_SEEDS = range(200)
_n = sympy.Symbol("n")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {quad_pattern_from_differences.id: quad_pattern_from_differences}
        )
    )


def _solve(firsts, big_k, t_k, m, t_m) -> dict:
    """Every graded value from the printed givens, term by term."""
    gap = firsts[1] - firsts[0]
    diffs = [firsts[0] + j * gap for j in range(big_k)]  # diffs[j-1] = T_{j+1} − T_j
    t1 = t_m - sum(diffs[: m - 1])
    terms = [t1]
    for j in range(big_k - 1):
        terms.append(terms[-1] + diffs[j])
    a, b, c = sympy.symbols("a b c")
    fit = sympy.solve(
        [a * i**2 + b * i + c - terms[i - 1] for i in (1, 2, 3)], [a, b, c]
    )
    return {
        "f_into": t_k - terms[big_k - 2],
        "T_prev": terms[big_k - 2],
        "a": fit[a],
        "b": fit[b],
        "general_term": fit[a] * _n**2 + fit[b] * _n + fit[c],
    }


def _printed(p):
    f1, s = p["f1"], p["s_drawn"]
    return (f1, f1 + s, f1 + 2 * s), p["K"], p["T_K"], p["m"], p["T_m"]


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        want = _solve(*_printed(p))
        assert want["T_prev"] + want["f_into"] == p["T_K"], seed
        for key in _KEYS:
            assert sympy.simplify(p[key] - want[key]) == 0, (seed, key)


def _source(**changes):
    """The source's numbers as params, through the generator's own replay."""
    from content.problems import quad_pattern_from_differences as mod
    from problem_instantiation_tool.model import ProblemModel, replay

    drawn = dict(f1=1, s_drawn=2, K=99, T_K=9632, m=3, T_m=32)
    drawn.update(changes)
    blank = ProblemModel("x", mod._givens(drawn), mod._asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, mod.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2024 November P1 Q2.2, numbers only: first differences 1; 3; 5, T99 = 9632,
    # T3 = 32
    got = _source()
    assert (got["f_into"], got["T_prev"]) == (195, 9437)
    assert (got["a"], got["b"], got["c"]) == (1, -2, 29)
    assert got["general_term"] == _n**2 - 2 * _n + 29
    assert _solve((1, 3, 5), 99, 9632, 3, 32)["T_prev"] == 9437


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in range(400)]
    assert len({p["s_drawn"] for p in ps}) == 12
    assert {isinstance(p["a"], int) for p in ps} == {True, False}  # halves too
    assert {p["f1"] > 0 for p in ps} == {True, False}
    assert len({p["K"] for p in ps}) > 80
    assert len({p["m"] for p in ps}) == 6


def test_an_odd_second_difference_keeps_every_term_whole():
    # numbers only: s = 3 gives a = 3/2, b = f1 − 9/2; T_n stays whole
    got = _source(f1=2, s_drawn=3, K=40, T_K=2306, m=2, T_m=7)
    assert got["a"] == sympy.Rational(3, 2) and got["b"] == sympy.Rational(-5, 2)
    for i in range(1, 50):
        assert got["general_term"].subs(_n, i).is_integer, i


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
        assert r.marks_awarded == 5 == r.marks_possible, seed
    inst = eng.instantiate(_ID, seed=3)
    p = inst.params
    # the Kth first difference taken in place of the (K − 1)th
    assert _rate(inst, {"f_into": p["f_into"] + p["s"]}).marks_awarded == 4


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert quad_pattern_from_differences_in_scope(inst) == [], seed


def _in_scope(params):
    return quad_pattern_from_differences_in_scope(types.SimpleNamespace(params=params))


def test_predicate_accepts_the_source_pattern():
    assert _in_scope(_source()) == []


def test_predicate_rejects_a_misprinted_far_term():
    reasons = _in_scope({**_source(), "T_K": 9633})
    assert any("walking from T_3 gives 9632" in r for r in reasons)


def test_predicate_rejects_constant_first_differences():
    assert any("linear" in r for r in _in_scope({**_source(), "s_drawn": 0}))


def test_predicate_rejects_a_second_part_that_prints_the_first_answer():
    reasons = _in_scope({**_source(), "m": 98, "T_m": 9437})
    assert any("first part asks" in r for r in reasons)


def test_template_builds_both_parts():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.sequences import template_quad_pattern_from_differences

    assert PROBLEMS[_ID].template is template_quad_pattern_from_differences
    card = template_quad_pattern_from_differences(_source())
    assert [(sp.part, sp.marks, sp.auto_marks) for sp in card.subparts] == [
        ("previous", 3, 2),
        ("general_term", 5, 3),
    ]
    assert r"1;\ 3;\ 5" in card.instruction
    assert "T_{98} = 9632 - 195 = 9437" in card.subparts[0].memo_steps[-1]
    assert card.subparts[1].memo_steps[-1] == "T_n = n^{2} - 2 n + 29"


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.quad_pattern_from_differences import model

    return model(_eng().instantiate(_ID, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in quad_pattern_from_differences.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == ["previous", "general_term"]
    for a in m.asks:
        assert list(a.answers) == by_part[a.key], a.key


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.quad_pattern_from_differences import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_a_wrong_a_is_followed_through_to_b():
    # numbers only: a taken as s rather than s/2; b worked honestly from it earns
    # follow-through
    from content.problems.quad_pattern_from_differences import OPS
    from problem_instantiation_tool.model import check

    for seed in range(30):
        m = _model(seed)
        g, ans = m.givens, m.answers()
        a = 2 * ans["a"]
        typed = {"a": a, "b": g["f1"] - 3 * a}
        verdicts = [v for v in check(m, OPS, typed) if v.ask == "general_term"]
        status = {v.name: v.status for v in verdicts if v.name in typed}
        assert status == {"a": "wrong", "b": "follow_through"}, seed


def test_quad_a_of_an_even_second_difference_is_an_int():
    from content.steps.sequences import quad_a

    assert quad_a(4) == 2 and isinstance(quad_a(4), int)
    assert quad_a(-3) == sympy.Rational(-3, 2)
