"""
``cylinder_rolled_sheet`` (2025 November P1 Q10): a sheet rolled into an open
cylinder; its volume shown, then the x that maximises it.

The generator's answers are never trusted: the perimeter is read off the printed
stem and the printed V off the show-that, and the cylinder is built from the
geometry (r = x/(2π), h = P/2 − x). The printed V must agree with it, and the
best x is found without calculus, by a ternary search on the volume over the
sheet's domain. Every mark is round-tripped through the verifier, and the F1
predicate is exercised both ways. Numbers only.
"""

import math
import re

import pytest
import sympy

from content.problems.cylinder_rolled_sheet import (
    HALF_PERIMETERS,
    cylinder_rolled_sheet,
    source_params,
)
from content.scope.cylinder_rolled_sheet import cylinder_rolled_sheet_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.calculus import template_cylinder_rolled_sheet

_SEEDS = range(200)
_ID = cylinder_rolled_sheet.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: cylinder_rolled_sheet}))


def _read(params):
    card = template_cylinder_rolled_sheet(params)
    perimeter = int(re.search(r"perimeter of (\d+) units", card.instruction).group(1))
    shown = re.search(
        r"\\dfrac\{(\d+)x\^\{2\}\}\{4\\pi\}", card.subparts[0].instruction
    )
    return perimeter, int(shown.group(1))


def _volume(x, perimeter):
    r, h = x / (2 * math.pi), perimeter / 2 - x
    return math.pi * r * r * h


def _best_x(perimeter):
    lo, hi = 0.0, perimeter / 2
    for _ in range(200):
        a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if _volume(a, perimeter) < _volume(b, perimeter):
            lo = a
        else:
            hi = b
    return (lo + hi) / 2


def test_the_printed_volume_is_the_cylinders():
    eng = _eng()
    for seed in _SEEDS:
        perimeter, coefficient = _read(eng.instantiate(_ID, seed=seed).params)
        for x in (1.0, perimeter / 5, perimeter / 3):
            printed = coefficient * x**2 / (4 * math.pi) - x**3 / (4 * math.pi)
            assert printed == pytest.approx(_volume(x, perimeter)), seed


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        perimeter, _ = _read(p)
        best = _best_x(perimeter)
        assert float(p["x_max"]) == pytest.approx(best, abs=1e-6), seed
        assert best > perimeter / 2 - best, seed  # x > h at the optimum
        x = sympy.Symbol("x")
        for at in (1, 2, 7):  # the derivative against a difference quotient
            slope = (
                _volume(at + 1e-6, perimeter) - _volume(at - 1e-6, perimeter)
            ) / 2e-6
            assert float(
                p["derivative"].subs({v: at for v in p["derivative"].free_symbols})
            ) == (pytest.approx(slope, rel=1e-5)), (seed, x)


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q10 (numbers only): perimeter 50; V = 25x²/(4π) − x³/(4π);
    # x = 50/3
    p = source_params()
    assert _read(p) == (50, 25)
    assert p["x_max"] == sympy.Rational(50, 3)
    assert _best_x(50) == pytest.approx(50 / 3, abs=1e-6)


def test_whole_and_third_answers_are_both_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in _SEEDS]
    assert {p["x_max"].q for p in ps} == {1, 3}
    assert {p["s"] for p in ps} <= set(HALF_PERIMETERS)


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        p = inst.params
        r = _rate(inst, p["derivative"], p["x_max"])
        assert r.marks_awarded == r.marks_possible == 2, seed


def test_the_calculator_decimal_earns_the_mark():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    r = _rate(inst, p["derivative"], round(float(p["x_max"]), 2))
    assert r.marks_awarded == 2


def test_the_height_for_x_loses_that_mark():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    r = _rate(inst, p["derivative"], p["s"] - p["x_max"])
    assert r.marks_awarded == 1


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert cylinder_rolled_sheet_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


_x = sympy.Symbol("x", positive=True)


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"perimeter": 0}, "not a positive whole number"),
        # the coefficient of a different sheet
        ({"volume": 30 * _x**2 / (4 * sympy.pi) - _x**3 / (4 * sympy.pi)}, "printed V"),
        ({"x_max": sympy.Rational(25, 3)}, "stored x_max"),
        ({"derivative": 50 * _x / (4 * sympy.pi)}, "stored derivative"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_sheet(changes, why):
    inst = _with(_eng().instantiate(_ID, seed=0), **source_params())
    reasons = cylinder_rolled_sheet_in_scope(_with(inst, **changes))
    assert any(why in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_cylinder_rolled_sheet
