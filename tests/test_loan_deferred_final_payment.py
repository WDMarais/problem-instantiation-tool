"""
``loan_deferred_final_payment`` (2025 November P1 7.3): a loan whose first
payments are missed; the months to the final payment, then the final payment.

The generator's answers are never trusted: the loan, the rate, the payment and the
two dates (the loan's and the first repayment's) are read off the printed card,
and the loan is run month by month — interest each month, the payment taken off
from the first repayment's month — until a month's balance with its interest is
at most the payment. No logs, no annuity formula. Every mark is round-tripped
through the verifier, and the F1 predicate is exercised both ways. Numbers only.
"""

import math
import re

import pytest

from content.problems.loan_deferred_final_payment import (
    MonthsNearWholeError,
    loan_deferred_final_payment,
    solve,
    source_params,
)
from content.scope.loan_deferred_final_payment import (
    loan_deferred_final_payment_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.finance import template_loan_deferred_final_payment

_SEEDS = range(200)
_ID = loan_deferred_final_payment.id
_MONTHS = (
    "January February March April May June July August September October "
    "November December"
).split()


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: loan_deferred_final_payment}))


def _rand(text):
    return float(re.sub(r"\s", "", text).replace(",", "."))


def _month(text):
    name, year = text.split()
    return int(year) * 12 + _MONTHS.index(name)


def _read(params):
    stem = template_loan_deferred_final_payment(params).instruction
    loan = _rand(re.search(r"loan of R([\d\s]+?) is", stem).group(1))
    rate = _rand(re.search(r"at ([\d,]+)% p\.a\.", stem).group(1))
    payment = _rand(re.search(r"repayment of R([\d\s]+?) at", stem).group(1))
    dates = re.findall(r"the end of (\w+ \d{4})", stem)
    return loan, rate, payment, _month(dates[1]) - _month(dates[0])


def _solve(params):
    """(months to the final payment, the final payment) by running the loan."""
    loan, rate, payment, first = _read(params)
    i = rate / 1200
    balance, month = loan, 0
    while True:
        month += 1
        balance *= 1 + i
        if month < first:
            continue
        if balance <= payment:
            return month, balance
        balance -= payment


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        months, final = _solve(p)
        assert months == p["months"], seed
        assert final == pytest.approx(p["final"], abs=0.005 + 1e-6), seed


def test_the_balance_grows_untouched_until_the_first_repayment():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        loan, rate, _, first = _read(p)
        grown = loan * (1 + rate / 1200) ** (first - 1)
        assert grown == pytest.approx(p["grown"], abs=0.005 + 1e-6), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 7.3 (numbers only): R900 000 at 6,8%, three payments missed,
    # R10 000 a month: A = R915 386,86; n = 129,42; 133 months; balance R4 173,55;
    # final payment R4 197,21
    p = source_params()
    assert p["grown"] == 915_386.86
    assert round(p["n"], 2) == 129.42
    assert p["months"] == 133
    assert p["left"] == pytest.approx(4173.55, abs=0.011)
    assert p["final"] == 4197.21
    months, final = _solve(p)
    assert (months, round(final, 2)) == (133, 4197.21)


def test_a_term_near_a_whole_number_is_refused():
    i = 0.068 / 12
    loan = 10_000 * (1 - (1 + i) ** -120) / i / (1 + i) ** 3
    drawn = {**source_params(), "loan": loan + 100}
    with pytest.raises(MonthsNearWholeError):
        solve(drawn)


def test_every_missed_count_is_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in _SEEDS]
    assert {p["missed"] for p in ps} == set(range(1, 7))


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def _answers(p):
    return [p[k] for k in ("grown", "n", "months", "part", "left", "final")]


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        r = _rate(inst, *_answers(inst.params))
        assert r.marks_awarded == r.marks_possible == 6, seed


def test_the_memos_balance_cut_to_the_cent_earns_its_mark():
    # the source's memo cuts 4 173,5596… to R4 173,55 where we round half up; a
    # balance a cent under ours still earns the mark (seed 0's is R16 647,92)
    inst = _eng().instantiate(_ID, seed=0)
    answers = _answers(inst.params)
    answers[4] = round(inst.params["left"] - 0.01, 2)
    assert _rate(inst, *answers).marks_awarded == 6


def test_the_payment_count_for_the_months_loses_that_mark():
    inst = _eng().instantiate(_ID, seed=0)
    answers = _answers(inst.params)
    answers[2] = math.ceil(inst.params["n"])
    assert _rate(inst, *answers).marks_awarded == 5


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert loan_deferred_final_payment_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


def _source():
    inst = _eng().instantiate(_ID, seed=0)
    return _with(inst, **source_params())


def test_the_predicate_passes_the_source():
    assert loan_deferred_final_payment_in_scope(_source()) == []


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"payment": 10_250}, "R500s"),
        ({"payment": 5_500}, "more than 360"),
        ({"payment": 500_000}, "under a year"),
        # A = 10 000 × annuity(120 months) exactly, nudged a rand: n ≈ 120,0
        ({"loan": 854_400}, "too near a whole number"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_loan(changes, why):
    reasons = loan_deferred_final_payment_in_scope(_with(_source(), **changes))
    assert any(why in r for r in reasons), reasons


def test_the_predicate_catches_a_wrong_stored_answer():
    reasons = loan_deferred_final_payment_in_scope(_with(_source(), final=4197.20))
    assert reasons == [], "a cent off is within the cent's tolerance"
    reasons = loan_deferred_final_payment_in_scope(_with(_source(), final=4207.21))
    assert any("stored as" in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_loan_deferred_final_payment
