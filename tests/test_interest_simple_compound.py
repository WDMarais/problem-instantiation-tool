"""
``interest_simple_compound`` (Cambridge 0580 2025 Specimen P4 14). Numbers only.

The generator's answers are never trusted: every number is read off the card's
stem and part prompts, and the answers recomputed year by year in exact
fractions (interest added each year, compound interest grown each year, the
years counted until the target is passed) and the rate found by bisection, not
by the memo's formulas and roots. The memo's rounded answers are checked against
those, every mark is round-tripped through the verifier, and the F1 predicate is
exercised both ways.
"""

import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import pytest
import sympy

from content.problems.interest_simple_compound import (
    answers,
    interest_simple_compound,
)
from content.scope.interest_simple_compound import interest_simple_compound_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE, NSC
from worksheets.templates.finance import template_interest_simple_compound

_SEEDS = range(200)
_D = r"&#36;([\d\xa0]+)"
_STEM = re.compile(
    rf"An amount of {_D} .* One {_D} earns simple interest at ([\d.]+)% per year"
    rf" and the other {_D} earns compound interest at ([\d.]+)% per year"
)
_YEARS = re.compile(r"after (\d+) years")
_TARGET = re.compile(rf"worth more than {_D}")
_SEPARATE = re.compile(rf"investment of {_D} .* After (\d+) years it is worth {_D}")
_LAST = re.compile(r"([\d.]+)(?:\\%| \\text\{ years\})?$")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {interest_simple_compound.id: interest_simple_compound}
        )
    )


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(interest_simple_compound.id, seed=seed)
    return inst, template_interest_simple_compound(inst.params, conv=conv)


def _money(text):
    return int(text.replace("\xa0", ""))


def _printed(card):
    """Every number the card prints, as (total, half, s, half, c, n, target,
    principal, years, amount)."""
    stem = _STEM.search(card.instruction).groups()
    prompts = {sp.part: sp.instruction for sp in card.subparts}
    n = int(_YEARS.search(prompts["values"])[1])
    target = _money(_TARGET.search(prompts["years"])[1])
    bp, by, ba = _SEPARATE.search(prompts["rate"]).groups()
    return (
        _money(stem[0]),
        _money(stem[1]),
        Fraction(stem[2]),
        _money(stem[3]),
        Fraction(stem[4]),
        n,
        target,
        _money(bp),
        int(by),
        _money(ba),
    )


def _solve(total, half, s, other, c, n, target, bp, by, ba):
    """Year by year: the simple half gains the same interest each year, the
    compound half grows by its rate each year; then the years to pass the target,
    and the rate by bisection on the growth."""
    assert total == half + other and half == other
    simple = Fraction(half)
    compound = Fraction(half)
    for _ in range(n):
        simple += Fraction(half) * s / 100
        compound += compound * c / 100
    increase = (simple + compound - total) / total * 100
    value, years = Fraction(half), 0
    while value <= target:
        value += value * c / 100
        years += 1
    lo, hi = 0.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if bp * (1 + mid / 100) ** by < ba else (lo, mid)
    return {
        "interest": simple - half,
        "simple_value": simple,
        "compound_value": compound,
        "increase": increase,
        "years": years,
        "rate": lo,
    }


def _round(x, key, n):
    v = Decimal(x.numerator) / Decimal(x.denominator) if isinstance(x, Fraction) else x
    v = Decimal(repr(v)) if isinstance(v, float) else v
    place = -n if key == "dp" else v.adjusted() - n + 1
    return v.quantize(Decimal(1).scaleb(place), rounding=ROUND_HALF_UP)


def _rounded(mine):
    """The answers as the paper wants them typed."""
    return {
        "interest": mine["interest"],
        "simple_value": mine["simple_value"],
        "compound_value": _round(mine["compound_value"], "dp", 2),
        "increase": _round(mine["increase"], "sf", 3),
        "years": mine["years"],
        "rate": _round(mine["rate"], "sf", 3),
    }


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        p = inst.params
        mine = _solve(*_printed(card))
        for key in ("interest", "simple_value", "compound_value", "increase"):
            assert Fraction(str(p[key])) == mine[key], (seed, key)
        assert p["years"] == mine["years"], seed
        assert abs(float(p["rate"]) - mine["rate"]) < 1e-9, seed


def test_the_memo_ends_each_part_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        want = _rounded(_solve(*_printed(card)))
        last = {
            "values": want["compound_value"],
            "increase": want["increase"],
            "years": want["years"],
            "rate": want["rate"],
        }
        for sp in card.subparts:
            got = _LAST.search(sp.memo_steps[-1])
            assert got, (seed, sp.memo_steps[-1])
            assert Decimal(got[1]) == Decimal(str(last[sp.part])), (seed, sp.part)


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q14: $2000 halves at 2.5% simple and 2%
    # compound for 8 years → 2400 and 2343.32; 18.6 (18.57 to 18.58...); past
    # $2500 after 12 years; $5000 to $7566 in 15 years → 2.80 (2.799...)
    mine = _solve(4000, 2000, Fraction(5, 2), 2000, 2, 8, 2500, 5000, 15, 7566)
    want = _rounded(mine)
    assert mine["interest"] == 400
    assert want["simple_value"] == 2400
    assert want["compound_value"] == Decimal("2343.32")
    assert 18.57 <= mine["increase"] < 18.59
    assert want["increase"] == Decimal("18.6")
    assert want["years"] == 12
    assert 2.799 <= mine["rate"] < 2.8
    assert want["rate"] == Decimal("2.80")


def _source():
    """The verifier for the source's numbers."""
    drawn = {
        "half": 2000,
        "s": sympy.Rational(5, 2),
        "c": sympy.Integer(2),
        "n": 8,
        "target": 2500,
        "b_principal": 5000,
        "b_years": 15,
        "b_amount": 7566,
    }
    params = drawn | answers(**drawn)
    return build_verifier_chain(interest_simple_compound.verifier_spec, params)


def _marks(verifier, *typed):
    steps = [SubmittedStep(a) for a in typed]
    return verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        # every step, as the mark scheme writes it: 5 + 2 + 3 + 3
        (("400", "2400", "2343.32", "18.6", "12", "2.80"), 13),
        # more accurate values, superfluous zeros dropped
        (("400", "2400", "2343.3188", "18.58", "12", "2.8"), 13),
        # a correct simple value earns the interest's B2 with it
        (("0", "2400", "2343.32", "18.6", "12", "2.8"), 13),
        # the interest alone: B2 of the B3
        (("400", "2000", "2343.32", "18.6", "12", "2.8"), 12),
        # money not to the cent, a 2 sf percentage: those marks go
        (("400", "2400", "2340", "19", "12", "2.80"), 3 + 3 + 3),
        (("400", "2400", "2343.3", "18.5", "11", "2.79"), 3),
        (("0", "0", "0", "0", "0", "0"), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    assert _marks(_source(), *typed) == marks


def test_every_step_grades_its_own_rounded_answer_on_every_draw():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(interest_simple_compound.id, seed=seed)
        card = template_interest_simple_compound(inst.params, conv=CAMBRIDGE)
        want = _rounded(_solve(*_printed(card)))
        typed = [str(want[k]) for k in want]
        assert _marks(inst.verifier, *typed) == 13, (seed, typed)


def test_the_memo_ticks_add_up_to_each_parts_marks():
    _, card = _card(1)
    for sp in card.subparts:
        engine = sum(
            line.engine for line in sp.memo_steps if isinstance(line, MemoLine)
        )
        hand = sum(line.hand for line in sp.memo_steps if isinstance(line, MemoLine))
        assert (engine, hand) == (sp.marks, 0), sp.part


def test_the_conventions_decide_the_currency_and_decimal_mark():
    _, cam = _card(1, CAMBRIDGE)
    _, nsc = _card(1, NSC)
    assert "&#36;" in cam.instruction and "R" in nsc.instruction
    assert "{,}" not in "".join(cam.subparts[0].memo_steps)
    assert "{,}" in "".join(nsc.subparts[0].memo_steps)


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(interest_simple_compound.id, seed=seed)
        assert interest_simple_compound_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"half": 950}, "not hundreds from $1000 to $5000"),
        ({"half": 2050}, "not hundreds from $1000 to $5000"),
        ({"s": Fraction(9, 4)}, "s = 9/4% not 1% to 6% in half percents"),
        ({"c": 7}, "c = 7% not 1% to 6%"),
        ({"n": 16}, "outside 2 to 15"),
        ({"half": 2000, "target": 2000}, "not hundreds above"),
        ({"half": 2000, "target": 4100}, "not hundreds above"),
        ({"b_principal": 900}, "not hundreds from $1000 to $10 000"),
        ({"b_years": 4}, "outside 5 to 20"),
        ({"b_principal": 1000, "b_years": 10, "b_amount": 5000}, "% a year"),
        ({"target": 2500.5}, "not whole numbers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(interest_simple_compound.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in interest_simple_compound_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[interest_simple_compound.id].template
        is template_interest_simple_compound
    )
