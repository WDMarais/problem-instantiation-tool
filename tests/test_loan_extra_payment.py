"""
A loan, an extra payment, and how much sooner it is paid off —
``loan_extra_payment`` (2024 Nov P1 7.3).

The generator's answers are never trusted: the loan is read off the card, the
instalments counted off its dates, and the balance stepped month by month (add a
month's interest, take off the payment) until it is cleared, rather than taken as
the present value of what is left as the generator does. The two routes differ
by the cents the instalment was rounded to, within the grader's band. Every mark
is round-tripped through the verifier, and the F1 predicate is exercised both
ways. Numbers only.
"""

import re
import types

from content.problems import loan_extra_payment as module
from content.problems.loan_extra_payment import loan_extra_payment
from content.scope.loan_extra_payment import loan_extra_payment_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.finance import template_loan_extra_payment as template

_KEYS = ("paid", "interest", "owed", "reduced", "earlier")
_MONTHS = (
    "January February March April May June July August September October "
    "November December"
).split()


def _all(n=200):
    eng = Engine(registry=InMemoryRegistry({loan_extra_payment.id: loan_extra_payment}))
    return [(s, eng.instantiate(loan_extra_payment.id, seed=s)) for s in range(n)]


def _rands(text: str) -> float:
    return float(re.sub(r"\s", "", text).replace(",", "."))


def _month_index(date: str) -> int:
    _, month, year = date.split()
    return 12 * int(year) + _MONTHS.index(month)


def _solve(card):
    stem = card.instruction
    loan = _rands(re.search(r"A loan of R([\d\s]+)", stem)[1])
    start = re.search(r"granted on (1 \w+ \d{4})", stem)[1]
    rate = float(re.search(r"at ([\d,]+)% p\.a\.", stem)[1].replace(",", "."))
    years = int(re.search(r"over (\d+) years", stem)[1])
    x = _rands(re.search(r"instalments of R([\d\s]+,\d\d),", stem)[1])
    ask = card.subparts[1].instruction
    on = re.search(r"On (1 \w+ \d{4})", ask)[1]
    extra = _rands(re.search(r"an extra R([\d\s]+)\.", ask)[1])
    k = _month_index(on) - _month_index(start)  # the first is a month after
    i = rate / 1200
    months = 12 * years
    owed = loan
    for _ in range(k):
        owed = owed * (1 + i) - x
    reduced = owed - extra
    still, paid_off = reduced, 0
    while still > 1e-9:
        still = still * (1 + i) - x
        paid_off += 1
    return (
        x * months,
        x * months - loan,
        owed,
        reduced,
        (months - k) - paid_off,
    )


def _close(a, b):
    return abs(a - b) <= max(1.0, 1e-4 * abs(b))


def test_every_answer_matches_a_month_by_month_schedule():
    for seed, inst in _all():
        p = inst.params
        got = _solve(template(p))
        want = tuple(p[k] for k in _KEYS)
        assert all(_close(g, w) for g, w in zip(got[:4], want[:4])), (seed, got, want)
        assert got[4] == want[4], (seed, got, want)


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P1 7.3: 2 300,98 × 60 = 138 058,80; interest 38 058,80; balance
    # 67 804,94 after 24 instalments; less 20 000 is 47 804,94; 12 months earlier
    p = module.source_params()
    assert p["instalment"] == 2300.98
    assert (p["paid"], p["interest"]) == (138058.80, 38058.80)
    assert (p["owed"], p["reduced"]) == (67804.94, 47804.94)
    assert (p["left"], p["payments"], p["earlier"]) == (36, 24, 12)
    assert round(p["n"], 1) == 23.8


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["rate"] for p in ps} == set(module.RATES)
    assert {p["years"] for p in ps} == set(module.YEARS)
    assert 0 in {p["earlier"] for p in ps}  # a small extra: same month, kept
    assert len({p["earlier"] for p in ps}) > 15
    assert {p["k"] % 12 == 0 for p in ps} == {True, False}  # off-anniversary too


def _rate(inst, **over):
    vals = {k: inst.params[k] for k in _KEYS} | over
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[k]) for k in _KEYS])
    )


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(60):
        p = inst.params
        full = _rate(inst)
        assert full.marks_awarded == 5 == full.marks_possible, seed
        # the balance over the instalments paid, not those still to come
        wrong = module.balance(p["instalment"], p["rate"], p["k"])
        if abs(wrong - p["owed"]) > 10:
            assert _rate(inst, owed=wrong).marks_awarded == 4, seed
        # n rounded down: one month too many saved
        assert _rate(inst, earlier=p["earlier"] + 1).marks_awarded == 4, seed


def test_typed_answers_score():
    for seed, inst in _all(30):
        p = inst.params
        typed = {k: f"{p[k]:.2f}" for k in _KEYS[:4]} | {"earlier": str(p["earlier"])}
        assert _rate(inst, **typed).marks_awarded == 5, seed


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert loan_extra_payment_in_scope(inst) == [], seed


def _fake(**over):
    return types.SimpleNamespace(params=module.source_params() | over)


def test_predicate_accepts_the_source():
    assert loan_extra_payment_in_scope(_fake()) == []


def test_predicate_rejects_bad_numbers():
    assert loan_extra_payment_in_scope(_fake(instalment=2301.00))
    assert loan_extra_payment_in_scope(_fake(earlier=11))
    assert loan_extra_payment_in_scope(_fake(k=50))  # under a year left
    assert loan_extra_payment_in_scope(_fake(extra=70_000))  # clears the loan


def test_the_card_shows_the_method():
    for _, inst in _all(40):
        p = inst.params
        card = template(p)
        assert [sp.suffix for sp in card.subparts] == ["1", "2"]
        assert [sp.auto_marks for sp in card.subparts] == [2, 3]
        steps = card.subparts[1].memo_steps
        assert len(steps) == 6
        assert rf"{p['months']} - {p['k']} = {p['left']}" in steps[0]


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[loan_extra_payment.id].template is template
