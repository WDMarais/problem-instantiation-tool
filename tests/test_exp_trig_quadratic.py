"""
An exponential equation in sin x, then the general solution —
``exp_trig_quadratic`` (2026 May/June P2 6.2).

The generator's answers are never trusted: the printed equation is read back from
its LaTeX and evaluated at every base angle of the memo's general solution (it
must hold, and the condition on sin x with it), and the base angles must be every
x in [0°; 360°) with sin x equal to the kept root, found by the calculator's
inverse sine. Every mark is round-tripped through the verifier, and the F1
predicate is exercised both ways.
"""

import math
import re
import types
from decimal import Decimal

import pytest
import sympy

from content.problems.exp_trig_quadratic import exp_trig_quadratic
from content.scope.exp_trig_quadratic import exp_trig_quadratic_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(300)
_N = r"(\d*)"
_OVER = re.compile(
    rf"\\dfrac{{(\d+)\^{{{_N}\\sin\^2 x}}}}{{(\d+)\\cdot (\d+)\^{{{_N}\\sin x}}}}=1"
)
_WITH = re.compile(
    rf"\\dfrac{{(\d+)\^{{{_N}\\sin\^2 x}}\\cdot (\d+)\^{{{_N}\\sin x}}}}{{(\d+)}}=1"
)


def _eng():
    return Engine(
        registry=InMemoryRegistry({exp_trig_quadratic.id: exp_trig_quadratic})
    )


def _k(s: str) -> int:
    return int(s) if s else 1


def _lhs(latex: str):
    """The printed left-hand side as a function of sin x."""
    if m := _OVER.fullmatch(latex):
        a, A, c, a2, B = m[1], _k(m[2]), int(m[3]), m[4], _k(m[5])
        assert a == a2
        return lambda s: int(a) ** (A * s * s) / (c * int(a) ** (B * s))
    m = _WITH.fullmatch(latex)
    assert m, latex
    a, A, a2, B, c = m[1], _k(m[2]), m[3], _k(m[4]), int(m[5])
    assert a == a2
    return lambda s: int(a) ** (A * s * s) * int(a) ** (B * s) / c


def _base_angles(kept: float) -> set[float]:
    """Every x in [0°; 360°) with sin x = kept, to two decimals."""
    x = math.degrees(math.asin(kept))
    return {round(x % 360, 2), round((180 - x) % 360, 2)}


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(exp_trig_quadratic.id, seed=seed).params
        lhs = _lhs(p["equation_latex"])
        kept = float(p["answer_sin"])
        assert math.isclose(lhs(kept), 1, rel_tol=1e-12), seed
        assert (kept < 0) == (p["condition_latex"] == r"\sin x<0"), seed
        printed = {float(x) for x in p["base_angles"]}
        assert all(
            math.isclose(a, b, abs_tol=0.011)
            for a, b in zip(sorted(printed), sorted(_base_angles(kept)))
        ), seed
        assert len(printed) == len(_base_angles(kept)), seed
        for x in printed:
            assert math.isclose(lhs(math.sin(math.radians(x))), 1, abs_tol=1e-3), seed


def test_the_rejected_root_also_solves_the_quadratic_and_breaks_the_condition():
    eng = _eng()
    for seed in range(100):
        p = eng.instantiate(exp_trig_quadratic.id, seed=seed).params
        lhs = _lhs(p["equation_latex"])
        r = float(p["rejected"])
        assert math.isclose(lhs(r), 1, rel_tol=1e-12), seed
        assert (r < 0) != (float(p["kept"]) < 0), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q6.2: 2^(3sin²x) / (4·2^(sin x)) = 1 with sin x < 0 gives
    # sin x = −2/3, x = 221,81° + k·360° or 318,19° + k·360° (numbers only)
    lhs = _lhs(r"\dfrac{2^{3\sin^2 x}}{4\cdot 2^{\sin x}}=1")
    assert math.isclose(lhs(-2 / 3), 1, rel_tol=1e-12)
    assert math.isclose(lhs(1), 1, rel_tol=1e-12)
    assert _base_angles(-2 / 3) == {221.81, 318.19}


def test_the_source_is_drawn():
    eng = _eng()
    found = False
    for seed in range(400):
        p = eng.instantiate(exp_trig_quadratic.id, seed=seed).params
        if p["equation_latex"] == r"\dfrac{2^{3\sin^2 x}}{4\cdot 2^{\sin x}}=1":
            found = p["sign"] < 0
            assert p["steps"][-1] == (
                r"x=221,81^\circ+k\cdot 360^\circ\ \text{or}\ "
                r"x=318,19^\circ+k\cdot 360^\circ,\ k\in\mathbb{Z}"
            )
            break
    assert found


def test_both_conditions_both_printed_forms_and_one_family_are_drawn():
    eng = _eng()
    ps = [eng.instantiate(exp_trig_quadratic.id, seed=s).params for s in range(400)]
    assert {(p["sign"], p["b_coef"] > 0) for p in ps} == {
        (-1, True),
        (-1, False),
        (1, True),
        (1, False),
    }
    ones = sum(abs(p["kept"]) == 1 for p in ps)
    assert 0 < ones < 80  # about a tenth, not the two-fifths of the raw cases


def _rate(inst, answer):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


def test_the_kept_value_round_trips_through_the_verifier():
    eng = _eng()
    for seed in range(20):
        inst = eng.instantiate(exp_trig_quadratic.id, seed=seed)
        p = inst.params
        right = _rate(inst, p["answer_sin"])
        assert right.is_correct and right.marks_awarded == 1, seed
        wrong = sympy.Rational(p["rejected"].numerator, p["rejected"].denominator)
        assert _rate(inst, wrong).marks_awarded == 0, seed


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(exp_trig_quadratic.id, seed=seed)
        assert exp_trig_quadratic_in_scope(inst) == [], seed


def _source(**changes):
    p = {
        "base": 2,
        "c": 4,
        "a_coef": 3,
        "b_coef": 1,
        "sign": -1,
        "base_angles": (Decimal("221.81"), Decimal("318.19")),
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert exp_trig_quadratic_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"c": 6}, "not a power"),
        ({"a_coef": 2}, "factorise"),
        ({"a_coef": 1, "b_coef": 3, "c": 16, "sign": 1}, "satisfy"),
        ({"base_angles": (Decimal("41.81"), Decimal("138.19"))}, "is not"),
    ],
    ids=["c-not-power", "irrational", "no-root-in-range", "wrong-quadrant"],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    assert any(match in r for r in exp_trig_quadratic_in_scope(_source(**change)))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_exp_trig_quadratic

    assert PROBLEMS[exp_trig_quadratic.id].template is template_exp_trig_quadratic
