"""
``bounds_greatest_speed`` (Cambridge 0580 2025 Specimen P4 23). Numbers only.

The generator's answers are never trusted: the distance and the minutes are read
off the card, and the greatest speed recomputed in decimals as the largest of
distance/time over the corners of the two bounds' intervals, not by the memo's
"upper over lower". The memo's rounded answer is checked against it, every mark
is round-tripped through the verifier, and the F1 predicate is exercised both
ways.
"""

import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import pytest
import sympy

from content.problems.bounds_greatest_speed import answers, bounds_greatest_speed
from content.scope.bounds_greatest_speed import bounds_greatest_speed_in_scope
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
from worksheets.templates.algebra import template_bounds_greatest_speed

_SEEDS = range(300)
_STEM = re.compile(r"A walk is ([\d.]+) km long.* takes (\d+) minutes")
_LAST = re.compile(r"= ([\d.]+)\\ \\text\{km/h\}$")


def _eng():
    return Engine(
        registry=InMemoryRegistry({bounds_greatest_speed.id: bounds_greatest_speed})
    )


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(bounds_greatest_speed.id, seed=seed)
    return inst, template_bounds_greatest_speed(inst.params, conv=conv)


def _printed(card):
    d, t = _STEM.search(card.instruction).groups()
    return Fraction(d), int(t)


def _solve(distance, minutes):
    """The greatest distance/time over the corners of the bounds: each measure
    lies within half its unit either side."""
    ds = (distance - Fraction(1, 20), distance + Fraction(1, 20))
    ts = (Fraction(minutes) - Fraction(1, 2), Fraction(minutes) + Fraction(1, 2))
    best = max((d / (t / 60), d) for d in ds for t in ts)
    return best[1], best[0]


def _sf3(x):
    v = Decimal(x.numerator) / Decimal(x.denominator)
    return v.quantize(Decimal(1).scaleb(v.adjusted() - 2), rounding=ROUND_HALF_UP)


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        upper, speed = _solve(*_printed(card))
        assert Fraction(str(inst.params["distance_upper"])) == upper, seed
        assert Fraction(str(inst.params["speed"])) == speed, seed


def test_the_memo_ends_with_the_rounded_speed():
    for seed in _SEEDS:
        _, card = _card(seed)
        _, speed = _solve(*_printed(card))
        got = _LAST.search(card.worked_steps[-1])
        assert got, (seed, card.worked_steps[-1])
        assert Decimal(got[1]) == _sf3(speed), seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q23: 7.9 km to the nearest 100 m in 133
    # minutes to the nearest minute → 7.95 and 132.5, 3.6 km/h
    upper, speed = _solve(Fraction(79, 10), 133)
    assert upper == Fraction("7.95")
    assert speed == Fraction("3.6")


def _source():
    drawn = {"distance": sympy.Rational(79, 10), "minutes": 133}
    params = drawn | answers(**drawn)
    return build_verifier_chain(bounds_greatest_speed.verifier_spec, params)


def _marks(verifier, *typed):
    steps = [SubmittedStep(a) for a in typed]
    return verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("7.95", "3.6"), 3),
        (("7.95", "3.60"), 3),
        # a correct speed earns the bound's B1 with it
        (("0", "3.6"), 3),
        # the bound, then the speed from the measured values: B1 only
        (("7.95", "3.56"), 1),
        (("7.85", "3.55"), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    assert _marks(_source(), *typed) == marks


def test_every_draw_grades_its_rounded_answers_to_full_marks():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(bounds_greatest_speed.id, seed=seed)
        card = template_bounds_greatest_speed(inst.params, conv=CAMBRIDGE)
        upper, speed = _solve(*_printed(card))
        typed = (str(Decimal(upper.numerator) / upper.denominator), str(_sf3(speed)))
        assert _marks(inst.verifier, *typed) == 3, (seed, typed)


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [line for line in card.worked_steps if isinstance(line, MemoLine)]
    assert sum(line.engine for line in lines) == 3
    assert sum(line.hand for line in lines) == 0


def test_the_conventions_decide_the_decimal_mark():
    _, cam = _card(1, CAMBRIDGE)
    _, nsc = _card(1, NSC)
    assert "{,}" not in "".join(cam.worked_steps)
    assert "{,}" in "".join(nsc.worked_steps)
    assert "," in nsc.instruction.split(" km")[0]


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(bounds_greatest_speed.id, seed=seed)
        assert bounds_greatest_speed_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"distance": sympy.Rational(19, 10)}, "outside 2.0 to 15.0"),
        ({"distance": sympy.Rational(159, 20)}, "not to 1 decimal place"),
        ({"minutes": 133.5}, "not a whole number of minutes"),
        ({"distance": sympy.Rational(79, 10), "minutes": 60}, "outside 3 to 6"),
        ({"distance": sympy.Rational(79, 10), "minutes": 200}, "outside 3 to 6"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(bounds_greatest_speed.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in bounds_greatest_speed_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[bounds_greatest_speed.id].template is template_bounds_greatest_speed
