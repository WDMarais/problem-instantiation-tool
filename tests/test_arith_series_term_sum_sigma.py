"""
Sequences & series — ``arith_series_term_sum_sigma`` (the shared-stem compound,
NSC P1: one arithmetic series, which term, Sₙ, a Σ from part-way).

The generator's answers are never trusted: from each instance's printed first
three terms, the series is listed term by term until it reaches the value, the
partial sums are added up one term at a time and fitted against the Sₙ given,
and the Σ is added term by term over its printed limits. All three marks are
round-tripped through the verifier, and the F1 predicate is exercised both ways.
"""

import types

import sympy

from content.problems.arith_series_term_sum_sigma import arith_series_term_sum_sigma
from content.scope.arith_series_term_sum_sigma import (
    arith_series_term_sum_sigma_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["n_term", "sum_expr", "sigma"]
_SEEDS = range(200)
_n = sympy.Symbol("n")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {arith_series_term_sum_sigma.id: arith_series_term_sum_sigma}
        )
    )


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _walk(terms, value, m, upto=None) -> dict:
    """The series listed out from its first three terms."""
    t1, t2, _ = terms
    d = t2 - t1
    listed = [t1]
    while listed[-1] != value:
        listed.append(listed[-1] + d)
        assert len(listed) < 1000, "the value is never reached"
    big_n = len(listed)
    partial = [sum(listed[:k]) for k in range(1, big_n + 1)]
    return {
        "n_term": big_n,
        "partial": partial,
        "sigma": sum(listed[m - 1 : big_n]),
    }


def test_every_answer_matches_the_series_listed_out():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(arith_series_term_sum_sigma.id, seed=seed).params
        got = _walk(p["terms"], p["value"], p["m"])
        assert (p["n_term"], p["sigma"]) == (got["n_term"], got["sigma"]), seed
        # Sₙ agrees with the added-up partial sums at every n
        for k, s in enumerate(got["partial"], start=1):
            assert p["sum_expr"].subs(_n, k) == s, (seed, k)
        assert isinstance(p["sum_expr"], sympy.Add), seed  # two terms, simplified


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q2.1: 6; 10; 14, the term 602 is the 150th, Sₙ = 2n² + 4n,
    # the Σ from 100 to 150 is 25 602 (numbers only)
    got = _walk([6, 10, 14], 602, 100)
    assert (got["n_term"], got["sigma"]) == (150, 25602)
    from content.problems.arith_series_term_sum_sigma import s_of

    assert s_of(6, 4) == 2 * _n**2 + 4 * _n


def test_draws_exercise_variety():
    eng = _eng()
    ps = [
        eng.instantiate(arith_series_term_sum_sigma.id, seed=s).params for s in _SEEDS
    ]
    assert len({p["sigma"] for p in ps}) > 190
    assert len({(p["a"], p["d"]) for p in ps}) > 80
    assert {p["d"] > 0 for p in ps} == {True, False}


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(arith_series_term_sum_sigma.id, seed=seed))
        assert r.marks_awarded == 3 == r.marks_possible, seed
    inst = eng.instantiate(arith_series_term_sum_sigma.id, seed=3)
    p = inst.params
    a, d = p["a"], p["d"]
    # the classic slip: S_N − S_m, one term short
    s_m = int(p["sum_expr"].subs(_n, p["m"]))
    s_big = int(p["sum_expr"].subs(_n, p["n_term"]))
    assert _rate(inst, {"sigma": s_big - s_m}).marks_awarded == 2
    # Sₙ left unsimplified is not the simplified form asked for
    loose = "n/2*(2*({a}) + (n - 1)*({d}))".format(a=a, d=d)
    assert _rate(inst, {"sum_expr": loose}).marks_awarded == 2


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(arith_series_term_sum_sigma.id, seed=seed)
        assert arith_series_term_sum_sigma_in_scope(inst) == [], seed


def _source(**changes):
    p = {"terms": [6, 10, 14], "value": 602, "n_term": 150, "m": 100}
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_construction():
    assert arith_series_term_sum_sigma_in_scope(_source()) == []


def test_predicate_rejects_a_series_that_is_not_arithmetic():
    (why,) = arith_series_term_sum_sigma_in_scope(_source(terms=[6, 10, 15]))
    assert "not an arithmetic series" in why


def test_predicate_rejects_a_value_off_the_series():
    (why,) = arith_series_term_sum_sigma_in_scope(_source(value=600))
    assert "not a term" in why


def test_predicate_rejects_a_sigma_that_misses_the_term():
    (why,) = arith_series_term_sum_sigma_in_scope(_source(n_term=149))
    assert "does not end at" in why


def test_predicate_rejects_an_odd_difference():
    (why,) = arith_series_term_sum_sigma_in_scope(
        _source(terms=[6, 9, 12], value=603, n_term=200)
    )
    assert "halves" in why


def test_predicate_rejects_a_sum_with_no_n_term():
    # 2; 6; 10 sums to 2n²
    (why,) = arith_series_term_sum_sigma_in_scope(_source(terms=[2, 6, 10], value=598))
    assert "no n term" in why


# --- template + registration ------------------------------------------------


def test_template_builds_three_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.sequences import template_arith_series_term_sum_sigma

    p = _eng().instantiate(arith_series_term_sum_sigma.id, seed=2).params
    for detail in ("full", "short"):
        card = template_arith_series_term_sum_sigma(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [2, 2, 2]
        assert [sp.auto_marks for sp in card.subparts] == [1, 1, 1]
        assert all(sp.memo_steps for sp in card.subparts)
        assert not any("$" in step for sp in card.subparts for step in sp.memo_steps)
    sigma = template_arith_series_term_sum_sigma(p).subparts[2].display_math
    assert rf"\sum_{{n={p['m']}}}^{{{p['n_term']}}}" in sigma
    assert (
        PROBLEMS[arith_series_term_sum_sigma.id].template
        is template_arith_series_term_sum_sigma
    )


def test_the_paper_slot_takes_the_whole_question():
    from worksheets.paper import PAPERS, build_paper

    rendered = build_paper(PAPERS["2026_mj_p1"], seed=4)
    rows = [rs for rs in rendered if rs.slot.number.startswith("2.1")]
    assert [rs.slot.number for rs in rows] == ["2.1", "2.1.1", "2.1.2", "2.1.3"]
    assert [rs.slot.marks for rs in rows[1:]] == [2, 2, 2]
    assert not any(rs.warnings or rs.mark_warning for rs in rows)


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.arith_series_term_sum_sigma import model

    return model(_eng().instantiate(arith_series_term_sum_sigma.id, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in arith_series_term_sum_sigma.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == ["term", "sum_formula", "sigma"]
    for a in m.asks:
        assert list(a.answers) == by_part[a.key], a.key


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.arith_series_term_sum_sigma import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_a_slip_in_s_n_is_followed_through_to_the_sigma():
    # numbers only: Sₙ with (n + 1) for (n − 1); the Σ worked honestly from that
    # Sₙ earns follow-through
    from content.problems.arith_series_term_sum_sigma import OPS
    from problem_instantiation_tool.model import check

    m = _model(1)
    a, d, g = m.givens["a"], m.ask("term").result("d"), m.givens
    n = sympy.Symbol("n")
    wrong = sympy.expand(n / 2 * (2 * a + (n + 1) * d))
    sigma = wrong.subs(n, g["N"]) - wrong.subs(n, g["m"] - 1)
    typed = {"sum_expr": wrong, "sigma": sigma}
    status = {v.name: v.status for v in check(m, OPS, typed) if v.name in typed}
    assert status == {"sum_expr": "wrong", "sigma": "follow_through"}
