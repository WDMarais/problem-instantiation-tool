"""
``geo_sigma_upper_limit`` (2023 November P1 3.1): a geometric series from three
terms, its general term, then a Σ of it set equal to a total and solved for k.

The generator's answers are never trusted: ``_solve`` reads the ratio off the
printed terms, and finds k by adding the printed Σ's terms one at a time until
they reach the total. Every mark is round-tripped through the verifier, and the
F1 predicate is exercised both ways. Source numbers only.
"""

import types
from collections import defaultdict

import pytest
import sympy

from content.problems.geo_sigma_upper_limit import geo_sigma_upper_limit
from content.scope.geo_sigma_upper_limit import geo_sigma_upper_limit_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_ID = geo_sigma_upper_limit.id
_KEYS = [s["param_key"] for s in geo_sigma_upper_limit.verifier_spec]
_SEEDS = range(200)
n = sympy.Symbol("n")


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: geo_sigma_upper_limit}))


def _solve(p) -> dict:
    """Every graded result from what the card prints."""
    t1, t2 = sympy.Rational(p["t1"]), sympy.Rational(p["t2"])
    c, base = sympy.Rational(p["c"]), sympy.Rational(p["base"])
    terms, k = [], 0
    while sum(terms) < p["S"]:
        k += 1
        terms.append(c * base**k)
    assert sum(terms) == p["S"]
    return {
        "T_n": t1 * (t2 / t1) ** (n - 1),
        "s_first": terms[0],
        "power": base**k,
        "k": k,
    }


def test_every_result_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        want = _solve(p)
        for key in _KEYS:
            assert sympy.simplify(p[key] - want[key]) == 0, (seed, key)


def _source(**changes):
    """The source's numbers as params, through the generator's own replay."""
    from content.problems import geo_sigma_upper_limit as mod
    from problem_instantiation_tool.model import ProblemModel, replay

    drawn = dict(t1=3, t2=6, t3=12, c=sympy.Rational(3, 2), base=2, S=98301)
    drawn.update(changes)
    blank = ProblemModel("x", mod._givens(drawn), mod._asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, mod.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2023 November P1 Q3.1, numbers only: 3; 6; 12 → Tₙ = 3(2)^(n−1);
    # Σ (3/2)2^p = 98 301 → a = 3, r = 2, 2^k = 32 768, k = 15
    got = _source()
    assert sympy.simplify(got["T_n"] - 3 * 2 ** (n - 1)) == 0
    assert (got["s_first"], got["s_ratio"]) == (3, 2)
    assert got["power"] == 32768
    assert got["k"] == 15


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in range(400)]
    assert {p["t1"] for p in ps} == set(range(1, 11))
    assert {p["base"] for p in ps} == {2, 3, 4, 5}
    assert {p["k"] for p in ps} == set(range(6, 21))
    # c is a fraction when r does not divide a, whole when it does, 1 when a = r
    cs = {sympy.Rational(p["c"]) for p in ps}
    assert any(not x.is_integer for x in cs) and 1 in cs and 2 in cs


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
        assert r.marks_awarded == 4 == r.marks_possible, seed
    inst = eng.instantiate(_ID, seed=1)
    # the Σ's first term taken as its coefficient
    assert _rate(inst, {"s_first": inst.params["c"]}).marks_awarded == 3
    # the general term with the exponent n instead of n − 1
    a, r = inst.params["t1"], inst.params["ratio"]
    assert _rate(inst, {"T_n": a * r**n}).marks_awarded == 3


def test_an_equivalent_general_term_is_accepted():
    inst = _eng().instantiate(_ID, seed=1)
    a, r = inst.params["t1"], inst.params["ratio"]
    assert _rate(inst, {"T_n": sympy.Rational(a, r) * r**n}).marks_awarded == 4


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert geo_sigma_upper_limit_in_scope(inst) == [], seed


def _in_scope(params):
    return geo_sigma_upper_limit_in_scope(types.SimpleNamespace(params=params))


def test_predicate_accepts_the_source():
    assert _in_scope(_source()) == []


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"t3": 13}, "not geometric"),
        ({"S": 98300}, "no whole k"),
        ({"S": 93}, "added by hand"),
        ({"c": 3, "S": 196602}, "not the series"),
        ({"t1": 3, "t2": 3, "t3": 3}, "not a whole number of at least 2"),
        ({"S": 3 * (2**33 - 1)}, "ten-digit display"),
    ],
)
def test_predicate_rejects(changes, reason):
    p = {**_source(), **changes}
    assert any(reason in r for r in _in_scope(p)), _in_scope(p)


def test_template_builds_two_parts():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.sequences import template_geo_sigma_upper_limit

    assert PROBLEMS[_ID].template is template_geo_sigma_upper_limit
    card = template_geo_sigma_upper_limit(_source())
    assert card.display_math.startswith("3 + 6 + 12")
    assert [(sp.part, sp.marks, sp.auto_marks) for sp in card.subparts] == [
        ("general_term", 1, 1),
        ("sigma_limit", 4, 3),
    ]
    assert r"\frac{3}{2}(2)^{p} = 98\,301" in card.subparts[1].instruction
    assert card.subparts[1].memo_steps[-1].endswith("k = 15")


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.geo_sigma_upper_limit import model

    return model(_eng().instantiate(_ID, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in geo_sigma_upper_limit.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == ["general_term", "sigma_limit"]
    for a in m.asks:
        assert list(a.answers) == by_part[a.key], a.key


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.geo_sigma_upper_limit import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_a_slip_in_r_to_the_k_is_followed_through_to_k():
    # numbers only: Sₖ's denominator dropped, so rᵏ − 1 = S/a; k worked honestly
    # from that earns follow-through when it is a power of r
    from content.problems.geo_sigma_upper_limit import OPS
    from problem_instantiation_tool.model import check

    m = _model(1)
    r = m.results()["s_ratio"]
    wrong = r ** (m.results()["k"] + 1)
    typed = {"power": wrong, "k": m.results()["k"] + 1}
    status = {v.name: v.status for v in check(m, OPS, typed) if v.name in typed}
    assert status == {"power": "wrong", "k": "follow_through"}


def test_a_value_that_is_no_power_raises():
    from content.steps.sequences import NotAPowerError, exponent_of

    with pytest.raises(NotAPowerError):
        exponent_of(2, 1000)
    assert exponent_of(2, 32768) == 15
