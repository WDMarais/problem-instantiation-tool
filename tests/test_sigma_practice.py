"""
Σ both ways: ``geo_series_sigma`` (evaluate one) and ``series_to_sigma`` (write one).

The generators' answers are never trusted: the Σ is read back off the printed card and
added up term by term, and the written Σ is run from n = 1 to its upper limit and held
to the series the card prints. Every mark is round-tripped through the verifier, the
models are replayed, and the F1 predicates are exercised both ways. Numbers only.
"""

import functools
import re
import types

import pytest
import sympy

from content.model_catalogue import MODELS
from content.problems import geo_series_sigma as evaluate
from content.problems import series_to_sigma as write
from content.scope.geo_series_sigma import geo_series_sigma_in_scope
from content.scope.series_to_sigma import series_to_sigma_in_scope
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.generate import PROBLEMS
from worksheets.variants import _engine

_SEEDS = range(200)
_IDS = ("geo_series_sigma", "series_to_sigma")
n = sympy.Symbol("n")


@functools.cache
def _draws(pid):
    insts = [(seed, _engine().instantiate(pid, seed=seed)) for seed in _SEEDS]
    return [(s, inst, PROBLEMS[pid].template(inst.params)) for s, inst in insts]


def _number(tex: str) -> sympy.Rational:
    """A whole number or a \\frac, as the card prints it."""
    tex = tex.replace(" ", "").replace(r"\left(", "").replace(r"\right)", "")
    if m := re.fullmatch(r"(-?)\\frac\{(\d+)\}\{(\d+)\}", tex):
        return sympy.Rational(int(m[2]), int(m[3])) * (-1 if m[1] else 1)
    return sympy.Integer(tex)


_SIGMA = re.compile(
    r"\\sum_\{k=(\d+)\}\^\{(\d+)\} (?:\\left\()?(-(?=\\left|\d+\^)|-?\d+ \\cdot )?"
    r"(\\left\(.+?\\right\)|\d+)\^\{k(?: - (\d+))?\}(?:\\right\))?"
)


def test_the_printed_sigma_adds_up_to_the_answer():
    for seed, inst, card in _draws("geo_series_sigma"):
        low, high, head, base, shift = _SIGMA.fullmatch(card.display_math).groups()
        head = (head or "1").replace(r"\cdot", "").strip()
        c = -1 if head == "-" else int(head)
        terms = [
            c * _number(base) ** (k - int(shift or 0))
            for k in range(int(low), int(high) + 1)
        ]
        p = inst.params
        assert (terms[0], len(terms), sum(terms)) == (
            p["first"],
            p["n_terms"],
            p["answer"],
        ), seed


def _printed_series(display: str) -> list:
    """The numbers of ``a + b + c + \\dots + last``, each with its sign."""
    flat = display.replace(r" + \dots", "").replace(" ", "")
    return [_number(t) for t in re.findall(r"-?(?:\d+|\\frac\{\d+\}\{\d+\})", flat)]


def test_the_written_sigma_gives_back_the_printed_series():
    for seed, inst, card in _draws("series_to_sigma"):
        *shown, last = _printed_series(card.display_math)
        t_n, upper = inst.params["T_n"], inst.params["upper"]
        terms = [t_n.subs(n, i) for i in range(1, upper + 1)]
        assert terms[:3] == shown and terms[-1] == last, seed
        assert terms.count(last) == 1, seed  # no other upper limit ends there
        assert card.worked_steps[-1].startswith(rf"\sum_{{n=1}}^{{{upper}}}")


def test_a_source_shaped_sum():
    # 2022 May/June P1 3.1, numbers only: first term 1 024, nine terms, halving
    a, half = 1024, sympy.Rational(1, 2)
    p = {"c": 2048, "base": half, "shift": 0, "low": 1, "high": 9}
    p |= {"first": a, "n_terms": 9, "answer": sum(a * half**i for i in range(9))}
    m = evaluate.model(p)
    assert all(same(replay(m, evaluate.OPS)[k], v) for k, v in m.results().items())
    assert p["answer"] == 2044


def test_draws_exercise_variety():
    ps = [inst.params for _, inst, _ in _draws("geo_series_sigma")]
    assert {p["low"] for p in ps} == {0, 1, 2, 3, 4}
    assert {p["shift"] for p in ps} == {0, 1}
    assert {p["base"] for p in ps} == {-3, -2, 2, 3} | {
        sympy.Rational(1, q) for q in (2, 3, 4)
    }
    qs = [inst.params for _, inst, _ in _draws("series_to_sigma")]
    kinds = [p["kind"] for p in qs]
    assert 60 < kinds.count("arithmetic") < 140
    assert any(sympy.Rational(p["last"]).q > 1 for p in qs)


@pytest.mark.parametrize("pid", _IDS)
def test_the_model_replays_and_answers_what_is_graded(pid):
    fam, spec = MODELS[pid], PROBLEMS[pid].problem.verifier_spec
    for seed, inst, _ in _draws(pid):
        m = fam.model(inst.params)
        got = replay(m, fam.ops)
        assert all(same(got[k], v) for k, v in m.results().items()), seed
        (ask,) = m.asks
        assert list(ask.answers) == [s["param_key"] for s in spec]
        assert all(same(ask.result(k), inst.params[k]) for k in ask.answers), seed


@pytest.mark.parametrize("pid", _IDS)
def test_marks_round_trip_and_a_slip_costs_only_its_own(pid):
    spec = PROBLEMS[pid].problem.verifier_spec
    for seed, inst, card in _draws(pid)[:30]:
        right = [inst.params[s["param_key"]] for s in spec]
        for i in (*range(len(spec)), None):
            typed = [v + int(j == i) for j, v in enumerate(right)]
            r = inst.verifier.rate(
                SolutionAttempt(steps=[SubmittedStep(v) for v in typed])
            )
            lost = 0 if i is None else spec[i]["marks_possible"]
            assert r.marks_possible - r.marks_awarded == lost, (seed, i)
        assert sum(getattr(s, "engine", 0) for s in card.worked_steps) == (
            r.marks_possible
        )


def test_the_upper_limit_taken_for_the_number_of_terms_follows_through():
    # the usual slip on a Σ that doesn't start at 1
    p = next(i.params for _, i, _ in _draws("geo_series_sigma") if i.params["low"] == 3)
    m = evaluate.model(p)
    wrong = p["high"]
    typed = {
        "n_terms": wrong,
        "answer": sum(p["first"] * p["base"] ** i for i in range(wrong)),
    }
    status = {v.name: v.status for v in check(m, evaluate.OPS, typed)}
    assert (status["n_terms"], status["answer"]) == ("wrong", "follow_through")


def test_a_large_sum_is_exact_but_a_fraction_may_be_a_decimal():
    def marks(value, typed):
        spec = [s for s in evaluate.geo_series_sigma.verifier_spec][-1]
        return (
            build_verifier_chain(spec, {"answer": value})
            .rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
            .marks_awarded
        )

    assert (marks(3267, 3267), marks(3267, 3268)) == (2, 0)
    assert marks(sympy.Rational(364, 9), sympy.Rational("40.44")) == 2


# ── F1 predicates (independent, both directions) ──────────────────────────────


@pytest.mark.parametrize("pid", _IDS)
def test_every_draw_is_in_scope(pid):
    pred = {
        "geo_series_sigma": geo_series_sigma_in_scope,
        "series_to_sigma": series_to_sigma_in_scope,
    }[pid]
    for seed, inst, _ in _draws(pid):
        assert pred(inst) == [], seed


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"high": 2}, "nothing to sum"),
        ({"low": 0, "shift": 1}, "negative exponent"),
        ({"base": -1}, "ratio 0, 1 or -1"),
        ({"base": 0}, "ratio 0, 1 or -1"),
        ({"c": 3, "base": sympy.Rational(1, 2)}, "a fraction among the first"),
        ({"c": 9, "base": sympy.Rational(1, 3), "high": 8}, "denominator past 16"),
    ],
)
def test_the_sigma_predicate_rejects(changes, reason):
    p = {"c": 3, "base": 2, "shift": 0, "low": 1, "high": 6}
    ok = types.SimpleNamespace(params=p)
    assert geo_series_sigma_in_scope(ok) == []
    got = geo_series_sigma_in_scope(types.SimpleNamespace(params=p | changes))
    assert any(reason in r for r in got), got


@pytest.mark.parametrize(
    "terms, last, reason",
    [
        ((3, 7, 12), 40, "fits neither"),
        ((5, 5, 5), 5, "fits both"),
        ((3, 7, 11), 84, "is not a term"),
        ((3, 7, 11), 15, "written out"),
    ],
)
def test_the_series_predicate_rejects(terms, last, reason):
    p = types.SimpleNamespace(params={"terms": terms, "last": last})
    got = series_to_sigma_in_scope(p)
    assert any(reason in r for r in got), got


def test_the_scenarios_cover_both_types():
    ops = {
        kind: {mv.op for a in write.model(p).asks for mv in a.moves}
        for kind, p in write.SCENARIOS.items()
    }
    assert "which_term" in ops["arithmetic"] and "geo_which_term" in ops["geometric"]
