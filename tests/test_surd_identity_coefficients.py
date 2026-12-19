"""
Algebra — ``surd_identity_coefficients`` (NSC P1: equate the rational and surd
parts of a surd identity).

The generator's answers are never trusted: each instance's printed identity is
built in SymPy from its presented numbers, left minus right expanded, split into
its rational part and its √b coefficient, and both set to zero and solved for p
and a. All three marks are round-tripped through the verifier, and the F1
predicate is exercised both ways.
"""

import collections
import types

import sympy

from content.problems.surd_identity_coefficients import (
    combine,
    surd_identity_coefficients,
)
from content.scope.surd_identity_coefficients import surd_identity_coefficients_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["p", "a", "answer"]
_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {surd_identity_coefficients.id: surd_identity_coefficients}
        )
    )


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _solve(p) -> dict:
    pp, aa = sympy.symbols("p a")
    first = p["u"] if p["form"] == "int" else sympy.sqrt(p["u"])
    root_k = sympy.sqrt(p["k"])
    lhs = (first + root_k) * (first - root_k) + p["sign"] * sympy.sqrt(
        p["s"] ** 2 * p["b"]
    )
    rb = sympy.sqrt(p["b"])
    rhs = (p["alpha"] * pp + p["beta"]) + (p["gamma"] * aa + p["delta"] * pp) * rb
    diff = sympy.expand(lhs - rhs)
    surd_part = diff.coeff(rb)
    rational_part = sympy.expand(diff - surd_part * rb)
    assert not rational_part.has(sympy.Pow), rational_part  # no surd left over
    sol = sympy.solve([rational_part, surd_part], [pp, aa])
    return {"p": sol[pp], "a": sol[aa]}


def test_every_answer_matches_a_solve_of_the_printed_identity():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(surd_identity_coefficients.id, seed=seed).params
        got = _solve(p)
        assert (p["p"], p["a"]) == (got["p"], got["a"]), seed
        assert p["answer"] == combine(p["combo"], got["p"], got["a"]), seed


def test_the_source_numbers_are_reachable():
    # 2026 May/June P1 Q1.3: √128 = 8√2, then a − p (numbers, not words)
    eng = _eng()
    ps = [eng.instantiate(surd_identity_coefficients.id, seed=s).params for s in _SEEDS]
    assert any(p["s"] == 8 and p["b"] == 2 for p in ps)
    assert "a - p" in {p["combo"] for p in ps}


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(surd_identity_coefficients.id, seed=s).params for s in _SEEDS]
    assert len({p["answer"] for p in ps}) > 60
    assert {p["b"] for p in ps} == {2, 3, 5, 6, 7}
    assert {p["form"] for p in ps} == {"int", "surd"}
    assert collections.Counter(p["combo"] for p in ps).keys() == {
        "a - p",
        "a + p",
        "pa",
    }
    assert {p["gamma"] for p in ps} == {1, 2, 3}  # a needs a division sometimes


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(surd_identity_coefficients.id, seed=seed))
        assert r.marks_awarded == 3 == r.marks_possible, seed
    inst = eng.instantiate(surd_identity_coefficients.id, seed=3)
    # the classic slip: the surd term's sign dropped, so a is off
    p = inst.params
    assert _rate(inst, {"a": p["a"] + 1}).marks_awarded == 2


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(surd_identity_coefficients.id, seed=seed)
        assert surd_identity_coefficients_in_scope(inst) == [], seed


def _source(**changes):
    # (3 + √2)(3 − √2) + √128 = (p + 1) + (a − 2p)√2: p = 6, a = 20
    p = {
        "b": 2,
        "form": "int",
        "u": 3,
        "k": 2,
        "s": 8,
        "sign": 1,
        "alpha": 1,
        "beta": 1,
        "gamma": 1,
        "delta": -2,
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_a_well_posed_identity():
    assert surd_identity_coefficients_in_scope(_source()) == []
    assert _solve({**_source().params}) == {"p": 6, "a": 20}


def test_predicate_rejects_a_basis_that_is_not_square_free():
    (why,) = surd_identity_coefficients_in_scope(_source(b=8, s=2))
    assert "square-free" in why


def test_predicate_rejects_a_rational_conjugate():
    (why,) = surd_identity_coefficients_in_scope(_source(k=4))
    assert "rational" in why


def test_predicate_rejects_a_p_that_is_not_an_integer():
    # 2p + 1 = 7 is fine; 2p + 2 = 7 is not
    (why,) = surd_identity_coefficients_in_scope(_source(alpha=2, beta=2))
    assert "p = 5/2" in why


def test_predicate_rejects_an_a_that_is_not_an_integer():
    (why,) = surd_identity_coefficients_in_scope(_source(gamma=3))
    assert "a = 20/3" in why


# --- template + registration ------------------------------------------------


def test_template_shows_the_working_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.algebra import template_surd_identity_coefficients

    p = _eng().instantiate(surd_identity_coefficients.id, seed=2).params
    card = template_surd_identity_coefficients(p)
    assert rf"\sqrt{{{p['s'] ** 2 * p['b']}}}" in card.display_math
    assert rf"{p['s']}\sqrt{{{p['b']}}}" in card.worked_steps[1]
    assert card.worked_steps[-1].startswith(f"{p['combo']} = {p['answer']}")
    assert card.worked_steps[3].startswith(r"\text{rational parts: }")
    assert card.worked_steps[4].startswith(rf"\sqrt{{{p['b']}}}\text{{ parts: }}")
    short = template_surd_identity_coefficients(p, detail="short")
    assert len(short.worked_steps) < len(card.worked_steps)
    assert (
        PROBLEMS[surd_identity_coefficients.id].template
        is template_surd_identity_coefficients
    )


def test_the_paper_slot():
    from worksheets.paper import PAPERS, build_paper

    rendered = build_paper(PAPERS["2026_mj_p1"], seed=4)
    (row,) = [rs for rs in rendered if rs.slot.number == "1.3"]
    assert (row.slot.marks, row.slot.auto_marks) == (4, 3)
    assert not (row.warnings or row.mark_warning)


def test_the_memo_names_an_answer_that_is_the_surd_coefficient_itself():
    # the √b coefficient γa + δp is a + p when γ = δ = 1 and a − p when γ = 1,
    # δ = −1: then the asked value is read straight off the √b parts
    from worksheets.templates.algebra import template_surd_identity_coefficients

    eng = _eng()
    named = 0
    for seed in range(300):
        p = eng.instantiate(surd_identity_coefficients.id, seed=seed).params
        is_it = p["gamma"] == 1 and (p["combo"], p["delta"]) in (
            ("a + p", 1),
            ("a - p", -1),
        )
        last = template_surd_identity_coefficients(p).worked_steps[-1]
        assert ("read straight off" in last) is is_it, seed
        named += is_it
    assert named, "no seed in range draws the coincidence"
