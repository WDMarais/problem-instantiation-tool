"""
``finance_depreciation_rate_ratio`` — the straight-line rate from a fraction of
the price, with no amount of money given.

The oracle runs the book value forward from an arbitrary price: at the answered
rate, P(1 − i·n) must land on exactly k·P. The rest pins the phrasing (the fraction
lost is sometimes given instead of the fraction kept) and the pool width.
"""

from fractions import Fraction

from content.examples.depreciation import depreciation_rate_ratio
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.generate import PROBLEMS

_ID = depreciation_rate_ratio.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: depreciation_rate_ratio}))


def _params(seeds):
    eng = _eng()
    return [eng.instantiate(_ID, seed=s).params for s in seeds]


def test_the_rate_takes_the_price_to_the_given_fraction():
    price = Fraction(37_000)  # any price: it cancels
    for p in _params(range(200)):
        i = Fraction(str(p["answer"])) / 100
        assert price * (1 - i * p["years"]) == p["remaining"] * price, p


def test_the_rate_terminates_within_two_decimals():
    for p in _params(range(200)):
        assert (Fraction(str(p["answer"])) * 100).denominator == 1, p["answer"]


def test_a_whole_rate_is_an_int_so_it_prints_whole():
    for p in _params(range(200)):
        if float(p["answer"]).is_integer():
            assert isinstance(p["answer"], int), p["answer"]


def test_the_fraction_is_a_proper_one():
    for p in _params(range(200)):
        assert 0 < p["remaining"] < 1


def test_both_phrasings_appear():
    assert {p["given_as"] for p in _params(range(60))} == {"remaining", "lost"}


def test_the_lost_phrasing_prints_the_lost_fraction():
    entry = PROBLEMS[_ID]
    for p in _params(range(60)):
        card = entry.template(p)
        shown = 1 - p["remaining"] if p["given_as"] == "lost" else p["remaining"]
        if p["given_as"] == "remaining" and p["remaining"] == Fraction(1, 2):
            assert "halves" in card.instruction
        else:
            tex = rf"\tfrac{{{shown.numerator}}}{{{shown.denominator}}}"
            assert tex in card.instruction, (card.instruction, shown)
        assert "R" not in card.instruction.replace("Determine", "")


def test_the_pool_is_wide():
    assert len({p["variant"] for p in _params(range(400))}) >= 100


def test_the_answer_grades_and_a_near_miss_does_not():
    inst = _eng().instantiate(_ID, seed=3)
    ans = inst.params["answer"]

    def rate(a):
        return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(a)]))

    assert rate(ans).marks_awarded == 2
    assert rate(ans + 0.5).marks_awarded == 0
