"""
Growth over some months: the nominal rate, then the effective rate —
``monthly_growth_rate`` (2023 Nov P1 6.1).

The generator's answers are never trusted: P, A and n are read back off the
printed stem and r and the effective rate worked again in decimals. Every mark is
round-tripped through the verifier, the model is replayed, and the F1 predicate
is exercised both ways.
"""

import re
import types
from decimal import ROUND_HALF_UP, Decimal, getcontext

import sympy

from content.problems import monthly_growth_rate as module
from content.problems.monthly_growth_rate import monthly_growth_rate
from content.scope.monthly_growth_rate import monthly_growth_rate_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.finance import template_monthly_growth_rate as template

getcontext().prec = 50


def _all(n=200):
    eng = Engine(
        registry=InMemoryRegistry({monthly_growth_rate.id: monthly_growth_rate})
    )
    return [(s, eng.instantiate(monthly_growth_rate.id, seed=s)) for s in range(n)]


def _money(text: str) -> Decimal:
    return Decimal(re.sub(r"\s", "", text).replace(",", "."))


def _read(card):
    """(P, A, n) from the printed stem."""
    m = re.match(
        r"A deposit of R([\d\s]+) grows to R([\d\s,]+) in (\d+) months\.",
        card.instruction,
    )
    return _money(m[1]), _money(m[2]), int(m[3])


def _work(card):
    """(r to one decimal place, the effective rate from it), in decimals."""
    big_p, a, n = _read(card)
    exact = 1200 * ((a / big_p) ** (Decimal(1) / n) - 1)
    r = exact.quantize(Decimal("0.1"), ROUND_HALF_UP)
    eff = ((1 + r / 1200) ** 12 - 1) * 100
    return r, eff, exact


def test_every_answer_matches_an_independent_working():
    for seed, inst in _all():
        p = inst.params
        r, eff, _ = _work(template(p))
        assert p["rate"] == sympy.Rational(str(r)), seed
        assert abs(Decimal(str(sympy.N(p["effective"], 30))) - eff) < 1e-20, seed


def test_the_memo_prints_the_answers_it_grades():
    for seed, inst in _all():
        r, eff, _ = _work(template(inst.params))
        rate_part, eff_part = template(inst.params).subparts
        assert rate_part.memo_steps[-1] == f"r = {r}\\%".replace(".", "{,}"), seed
        two = eff.quantize(Decimal("0.01"), ROUND_HALF_UP)
        want = f"i_{{\\text{{eff}}}} = {two}\\%".replace(".", "{,}")
        assert eff_part.memo_steps[-1] == want, seed


def test_the_cent_never_moves_r_off_its_drawn_place():
    # A is the drawn rate's growth to the cent: the printed numbers give it back
    for principal in (1000, 18500, 50000):
        for months in (2, 6, 24):
            for tenths in (40, 87, 150):
                amount = module.grown(principal, tenths, months)
                got = module._solve(
                    {"principal": principal, "amount": amount, "months": months}
                )
                assert got["rate"] == sympy.Rational(tenths, 10)


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P1 Q6.1: R18 500 grows to R19 319,48 in 6 months, compounded
    # monthly; r = 8,7 %, and the effective rate is 9,06 % (numbers only)
    card = template(module.source_params())
    assert _read(card) == (Decimal(18500), Decimal("19319.48"), 6)
    r, eff, _ = _work(card)
    assert r == Decimal("8.7")
    assert eff.quantize(Decimal("0.01"), ROUND_HALF_UP) == Decimal("9.06")


def _rate(inst, r, eff):
    steps = [SubmittedStep(r), SubmittedStep(eff)]
    return inst.verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


def test_every_mark_round_trips():
    for seed, inst in _all(60):
        r, eff, exact = _work(template(inst.params))
        two = float(eff.quantize(Decimal("0.01"), ROUND_HALF_UP))
        assert _rate(inst, float(r), two) == 2, seed
        # r carried unrounded into the effective rate: the same answer to 2 dp
        unrounded = ((1 + exact / 1200) ** 12 - 1) * 100
        assert _rate(inst, float(exact), float(unrounded)) == 2, seed
        # the monthly rate given as r (not times 12): no rate mark
        assert _rate(inst, float(r) / 12, two) == 1, seed
        # the nominal rate given as the effective one: no effective mark
        assert _rate(inst, float(r), float(r)) == 1, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["months"] for p in ps} == set(module.MONTHS)
    rates = {p["rate"] for p in ps}
    assert min(rates) < 5 and max(rates) > 14
    assert min(p["principal"] for p in ps) < 5000
    assert max(p["principal"] for p in ps) > 45000


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert monthly_growth_rate_in_scope(inst) == [], seed


def _fake(**over):
    g = {"principal": 18500, "amount": sympy.Rational(1931948, 100), "months": 6}
    return types.SimpleNamespace(params=g | over)


def test_predicate_accepts_the_source():
    assert monthly_growth_rate_in_scope(_fake()) == []


def test_predicate_rejects_what_the_question_cannot_ask():
    assert monthly_growth_rate_in_scope(_fake(amount=sympy.Rational(18500)))
    assert monthly_growth_rate_in_scope(_fake(amount=sympy.Rational(1931948, 1000)))
    assert monthly_growth_rate_in_scope(_fake(months=1))
    assert monthly_growth_rate_in_scope(_fake(principal=18500.5))
    # R18 500 to R30 000 in 6 months is far past 15 %
    assert monthly_growth_rate_in_scope(_fake(amount=sympy.Rational(30000)))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[monthly_growth_rate.id].template is template
