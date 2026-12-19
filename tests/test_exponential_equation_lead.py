"""
``exponential_equation_lead`` (2025 November P1 1.1.4) — numbers only.

The generator's answers are never trusted: the printed equation is parsed back off
the card (a, k, b, c), the quadratic in u solved by the formula over the
rationals, u ≤ 0 rejected and each kept u turned into x by repeated division by
k. Every mark is round-tripped through the verifier, and the F1 predicate is
exercised both ways.
"""

import re
import types
from fractions import Fraction
from math import isqrt

import sympy

from content.problems.exponential_equation_lead import exponential_equation_lead
from content.scope.exponential_equation_lead import exponential_equation_lead_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.exponents import template_exponential_equation_lead as tpl

_SEEDS = range(300)
_ID = exponential_equation_lead.id


def _all():
    eng = Engine(registry=InMemoryRegistry({_ID: exponential_equation_lead}))
    return [(s, eng.instantiate(_ID, seed=s)) for s in _SEEDS]


def _coefficient(text: str) -> int:
    text = text.replace(" ", "")
    return {"": 1, "+": 1, "-": -1}.get(text, None) or int(text)


def _read(card):
    """(k, a, b, c) off "a \\cdot k^{2x} ± b \\cdot k^{x} ± c = 0"."""
    m = re.fullmatch(
        r"(-?\d*)(?: \\cdot )?(\d)\^\{2x\}"
        r"(?: ([+-]) (\d*)(?: \\cdot )?\d\^\{x\})?"
        r"(?: ([+-]) (\d+))? = 0",
        card.display_math,
    )
    assert m, card.display_math
    k = int(m[2])
    a = _coefficient(m[1])
    b = 0 if m[3] is None else _coefficient(m[3] + (m[4] or ""))
    c = 0 if m[5] is None else int(m[5] + m[6])
    return k, a, b, c


def _solve(card):
    k, a, b, c = _read(card)
    disc = b * b - 4 * a * c
    r = isqrt(disc)
    assert r * r == disc
    cands = {Fraction(-b + r, 2 * a), Fraction(-b - r, 2 * a)}
    valid = {u for u in cands if u > 0}
    xs = set()
    for u in valid:
        x = 0
        while u > 1:
            u, x = u / k, x + 1
        while u < 1:
            u, x = u * k, x - 1
        assert u == 1
        xs.add(x)
    return cands, valid, xs


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        cands, valid, xs = _solve(tpl(p))
        assert {sympy.Rational(f.numerator, f.denominator) for f in cands} == set(
            p["candidate_u"]
        ), seed
        assert len(valid) == len(p["valid_u"]), seed
        assert xs == set(p["x_roots"]), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q1.1.4: 2·2^(2x) − 9·2^x + 4 = 0 → u = 1/2 or 4, x = −1 or 2
    card = types.SimpleNamespace(display_math=r"2 \cdot 2^{2x} - 9 \cdot 2^{x} + 4 = 0")
    cands, valid, xs = _solve(card)
    assert cands == valid == {Fraction(1, 2), Fraction(4)}
    assert xs == {-1, 2}


def test_draws_reach_every_case():
    ps = [inst.params for _, inst in _all()]
    both = [p for p in ps if len(p["valid_u"]) == 2]
    frac_rejected = [p for p in ps if any(u < 0 and u.q > 1 for u in p["rejected_u"])]
    whole_rejected = [p for p in ps if any(u.q == 1 for u in p["rejected_u"])]
    assert both and frac_rejected and whole_rejected
    assert any(min(p["x_roots"]) >= 0 for p in ps)  # x is not always negative
    assert any(p["c_coef"] == 0 for p in ps)
    assert {p["base"] for p in ps} == {2, 3, 5}


def test_the_memo_factorises_then_rejects():
    for _, inst in _all()[:60]:
        p = inst.params
        steps = tpl(p).worked_steps
        assert steps[1].endswith("= 0") and steps[1].count("(") >= 1
        assert any("reject" in s for s in steps) == bool(p["rejected_u"])
        for x in p["x_roots"]:
            assert any(s.endswith(f"x = {x}") for s in steps)


def _rate(inst, *answers):
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_each_decision_carries_its_marks():
    for _, inst in _all()[:40]:
        p = inst.params
        right = (p["candidate_u"], p["valid_u"], p["x_roots"])
        assert _rate(inst, *right).marks_awarded == 4
        # kept a rejected root: the guard's mark goes
        assert _rate(inst, right[0], right[0], right[2]).marks_awarded == (
            4 if not p["rejected_u"] else 3
        )


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert exponential_equation_lead_in_scope(inst) == [], seed


def _fake(**over):
    half, four = sympy.Rational(1, 2), sympy.Integer(4)
    base = {
        "base": 2,
        "a_coef": 2,
        "b_coef": -9,
        "c_coef": 4,
        "candidate_u": frozenset({half, four}),
        "valid_u": frozenset({half, four}),
        "x_roots": frozenset({-1, 2}),
    }
    return types.SimpleNamespace(params=base | over)


def test_predicate_accepts_the_source():
    assert exponential_equation_lead_in_scope(_fake()) == []


def test_predicate_rejects_monic_no_solution_and_non_powers():
    assert exponential_equation_lead_in_scope(_fake(a_coef=1, b_coef=-5))
    # 2u² + 3u + 1: u = −1/2, −1, nothing survives
    assert exponential_equation_lead_in_scope(_fake(b_coef=3, c_coef=1))
    # 2u² − 7u + 3: u = 1/2, 3 — 3 is not a power of 2
    assert exponential_equation_lead_in_scope(_fake(b_coef=-7, c_coef=3))
    assert exponential_equation_lead_in_scope(_fake(x_roots=frozenset({1, 2})))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is tpl
