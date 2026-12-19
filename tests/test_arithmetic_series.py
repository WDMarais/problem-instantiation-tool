"""
``arithmetic_series`` (2023 November P1 2.1; 2024 November P1 2.1): one
arithmetic series asked as a far term, a sum, which term takes a value, and the
sum of the terms added when it is extended.

The generator's answers are never trusted: ``_solve`` works each one out from
what the card prints, walking the terms one at a time rather than using the
formulas. Every mark is round-tripped through the verifier, and the F1 predicate
is exercised both ways. Source numbers only.
"""

import types
from collections import defaultdict

import sympy

from content.problems.arithmetic_series import arithmetic_series
from content.scope.arithmetic_series import arithmetic_series_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [s["param_key"] for s in arithmetic_series.verifier_spec]
_SEEDS = range(200)
_n = sympy.Symbol("n")


def _eng():
    return Engine(registry=InMemoryRegistry({arithmetic_series.id: arithmetic_series}))


def _solve(terms, k, value, big_n, s_big) -> dict:
    """Every graded value from the printed givens, term by term."""
    a, d = terms[0], terms[1] - terms[0]
    seq = [a + i * d for i in range(max(k, big_n))]
    which = next(i + 1 for i in range(10_000) if a + i * d == value)
    return {
        "d": d,
        "T_k": seq[k - 1],
        "S_k": sum(seq[:k]),
        "general_term": d * _n + a - d,
        "n_value": which,
        "added": s_big - sum(seq[:k]),
    }


def _printed(p):
    a, d = p["a"], p["d_drawn"]
    return (a, a + d, a + 2 * d), p["k"], p["value"], p["N"], p["S_N"]


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(arithmetic_series.id, seed=seed).params
        want = _solve(*_printed(p))
        for key in _KEYS:
            assert sympy.simplify(p[key] - want[key]) == 0, (seed, key)


def _source(**changes):
    """A source's numbers as params, through the generator's own replay: 2023's
    by default, with an extension of our own (2023 asks none); 2024's with
    ``_2024``."""
    from content.problems import arithmetic_series as mod
    from problem_instantiation_tool.model import ProblemModel, replay

    drawn = dict(a=7, d_drawn=5, k=91, value=517, N=120, S_N=36540)
    drawn.update(changes)
    blank = ProblemModel("x", mod._givens(drawn), mod._asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, mod.OPS)}


_2024 = dict(k=20, N=75, S_N=14400)


def test_the_source_numbers_reproduce_its_answers():
    # 2023 November P1 Q2.1, numbers only: 7 + 12 + 17 + …, T91, S91, Tn = 517
    got = _source()
    assert (got["T_k"], got["S_k"], got["n_value"]) == (457, 21112, 103)
    assert got["general_term"] == 5 * _n + 2
    # 2024 November P1 Q2.1, numbers only: a = 7, d = 5, 20 terms; 75 terms sum
    # to 14 400
    got = _source(**_2024)
    assert got["S_k"] == 1090 and got["added"] == 13310
    assert _solve((7, 12, 17), 20, 517, 75, 14400)["added"] == 13310


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(arithmetic_series.id, seed=s).params for s in range(400)]
    assert len({p["d_drawn"] for p in ps}) == 20
    assert {p["a"] > 0 for p in ps} == {True, False}
    assert len({p["k"] for p in ps}) > 60
    assert len({p["n_value"] for p in ps}) > 80


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(arithmetic_series.id, seed=seed))
        assert r.marks_awarded == 6 == r.marks_possible, seed
    inst = eng.instantiate(arithmetic_series.id, seed=3)
    p = inst.params
    # T_k taken as a + kd: one term too far, that mark only
    assert _rate(inst, {"T_k": p["T_k"] + p["d"]}).marks_awarded == 5
    # the general term left unexpanded still earns its mark
    unexpanded = p["a"] + (_n - 1) * p["d"]
    assert _rate(inst, {"general_term": unexpanded}).marks_awarded == 6


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(arithmetic_series.id, seed=seed)
        assert arithmetic_series_in_scope(inst) == [], seed


def _in_scope(params):
    return arithmetic_series_in_scope(types.SimpleNamespace(params=params))


def test_predicate_accepts_the_source_series():
    assert _in_scope(_source()) == []
    assert _in_scope(_source(**_2024)) == []


def test_predicate_rejects_a_value_that_is_not_a_term():
    # numbers only: 518 is not 7 + 5(n − 1) for any whole n
    assert any("not a term" in r for r in _in_scope({**_source(), "value": 518}))


def test_predicate_rejects_a_value_that_is_t_k():
    assert any("repeats" in r for r in _in_scope({**_source(), "value": 457}))


def test_predicate_rejects_a_misprinted_s_n():
    reasons = _in_scope({**_source(**_2024), "S_N": 14401})
    assert any("sum to 14400" in r for r in reasons)


def test_predicate_rejects_no_extension():
    assert any("adds no terms" in r for r in _in_scope({**_source(**_2024), "N": 20}))


def test_template_builds_four_parts_in_either_display():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.sequences import template_arithmetic_series

    assert PROBLEMS[arithmetic_series.id].template is template_arithmetic_series
    card = template_arithmetic_series(_source())
    assert [(sp.part, sp.marks, sp.auto_marks) for sp in card.subparts] == [
        ("term", 3, 2),
        ("sum", 2, 1),
        ("which_term", 3, 2),
        ("added_sigma", 4, 1),
    ]
    assert "7 + 12 + 17" in card.instruction
    stated = template_arithmetic_series(_source(**_2024), display="stated")
    assert "first term $7$" in stated.instruction and "$20$ terms" in stated.instruction
    assert r"\sum_{n=21}^{75}" in stated.subparts[3].memo_steps[-1]


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.arithmetic_series import model

    return model(_eng().instantiate(arithmetic_series.id, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in arithmetic_series.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == ["term", "sum", "which_term", "added_sigma"]
    for a in m.asks:
        assert list(a.answers) == by_part[a.key], a.key


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.arithmetic_series import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_a_wrong_d_is_followed_through_to_t_k():
    # numbers only: d misread by one; T_k worked honestly from it earns
    # follow-through
    from content.problems.arithmetic_series import OPS
    from problem_instantiation_tool.model import check

    for seed in range(30):
        m = _model(seed)
        g, ans = m.givens, m.answers()
        d = ans["d"] + 1
        typed = {"d": d, "T_k": g["a"] + (g["k"] - 1) * d}
        verdicts = [v for v in check(m, OPS, typed) if v.ask == "term"]
        status = {v.name: v.status for v in verdicts}
        assert status == {"d": "wrong", "T_k": "follow_through"}, seed


def test_a_value_that_is_no_term_raises():
    import pytest

    from content.steps.sequences import NotATermError, which_term

    with pytest.raises(NotATermError):
        which_term(5 * _n + 2, 518)
