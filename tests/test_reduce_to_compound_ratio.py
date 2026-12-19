"""
Reduce to a compound-angle expansion, hence a double angle in terms of p —
``reduce_to_compound_ratio`` (2026 May/June P2 6.1).

The generator's answers are never trusted: the printed sum is evaluated
numerically from its four printed angles and the printed sign, the single ratio
must equal it, and the expression in p, evaluated at that value of p, must equal
the asked ratio of the printed double angle. Every mark is round-tripped through
the verifier, and the F1 predicate is exercised both ways.
"""

import math
import re
import types

import pytest
import sympy

from content.problems.reduce_to_compound_ratio import P, reduce_to_compound_ratio
from content.scope.reduce_to_compound_ratio import reduce_to_compound_ratio_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(300)
_TRIG = {"sin": math.sin, "cos": math.cos}


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {reduce_to_compound_ratio.id: reduce_to_compound_ratio}
        )
    )


def _printed_value(p) -> float:
    (f1, a1), (f2, a2), (f3, a3), (f4, a4) = p["factors"]

    def v(fn, deg):
        return _TRIG[fn](math.radians(deg))

    return v(f1, a1) * v(f2, a2) + p["printed_sign"] * v(f3, a3) * v(f4, a4)


def _ratio(latex: str) -> tuple[str, int]:
    m = re.fullmatch(r"\\(sin|cos) (\d+)\^\\circ", latex)
    assert m, latex
    return m[1], int(m[2])


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(reduce_to_compound_ratio.id, seed=seed).params
        value = _printed_value(p)
        assert math.isclose(float(p["answer_reduce"]), value, abs_tol=1e-12), seed
        # the ratio printed in the memo's answer line is the one graded
        fn, deg = _ratio(p["answer_reduce_latex"])
        assert math.isclose(_TRIG[fn](math.radians(deg)), value, abs_tol=1e-12), seed
        target, double = _ratio(p["target_latex"])
        want = _TRIG[target](math.radians(double))
        got = float(p["answer_hence"].subs(P, value))
        assert math.isclose(got, want, abs_tol=1e-12), seed
        assert double == 2 * deg, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q6.1: cos 330°.cos 365° + sin 175°.sin 210° is cos 35°,
    # and sin 70° = 2p√(1 − p²) (numbers only)
    p = {"factors": (("cos", 330), ("cos", 365), ("sin", 175), ("sin", 210))}
    p["printed_sign"] = 1
    value = _printed_value(p)
    assert math.isclose(value, math.cos(math.radians(35)), abs_tol=1e-12)
    expr = 2 * P * sympy.sqrt(1 - P**2)
    assert math.isclose(
        float(expr.subs(P, value)), math.sin(math.radians(70)), abs_tol=1e-12
    )


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(reduce_to_compound_ratio.id, seed=seed)
        assert reduce_to_compound_ratio_in_scope(inst) == [], seed


def test_every_function_sign_and_target_is_drawn():
    eng = _eng()
    seen = {
        (p["f"], p["op"], p["target"])
        for p in (
            eng.instantiate(reduce_to_compound_ratio.id, seed=s).params
            for s in range(400)
        )
    }
    assert len(seen) == 8


def test_the_memo_ends_on_the_answers():
    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(reduce_to_compound_ratio.id, seed=seed).params
        assert p["reduce_steps"][-1].endswith("=" + p["answer_reduce_latex"]), seed
        printed = {
            r"=2p\sqrt{1-p^2}": 2 * P * sympy.sqrt(1 - P**2),
            r"=2p^2-1": 2 * P**2 - 1,
            r"=1-2p^2": 1 - 2 * P**2,
        }
        assert printed[p["hence_steps"][-1]] == p["answer_hence"], seed


def _rate(inst, reduce, hence):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(reduce), SubmittedStep(hence)])
    )


def test_the_answers_round_trip_through_the_verifier():
    eng = _eng()
    for seed in range(20):
        inst = eng.instantiate(reduce_to_compound_ratio.id, seed=seed)
        p = inst.params
        right = _rate(inst, p["answer_reduce"], p["answer_hence"])
        assert right.is_correct and right.marks_awarded == 3, seed
        decimal = sympy.Float(round(float(p["answer_reduce"]), 2))
        assert _rate(inst, decimal, P).marks_awarded == 0, seed


def test_the_co_ratio_is_accepted():
    # the memo's other route: cos 35° is sin 55°
    eng = _eng()
    for seed in range(20):
        inst = eng.instantiate(reduce_to_compound_ratio.id, seed=seed)
        p = inst.params
        co = sympy.sin if p["f"] == "cos" else sympy.cos
        other = co(sympy.pi * (90 - p["theta"]) / 180)
        assert _rate(inst, other, p["answer_hence"]).marks_awarded == 3, seed


def _source(**changes):
    p = {
        "factors": (("cos", 330), ("cos", 365), ("sin", 175), ("sin", 210)),
        "printed_sign": 1,
        "f": "cos",
        "theta": 35,
        "target": "sin",
        "target_latex": r"\sin 70^\circ",
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert reduce_to_compound_ratio_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        (
            {"factors": (("cos", 30), ("cos", 365), ("sin", 175), ("sin", 210))},
            "no reduction",
        ),
        ({"printed_sign": -1}, "the expression is"),
        ({"theta": 45}, "special"),
        ({"target_latex": r"\sin 35^\circ"}, "2θ"),
    ],
    ids=["unreduced", "wrong-sign", "special", "not-double"],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    assert any(match in r for r in reduce_to_compound_ratio_in_scope(_source(**change)))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_reduce_to_compound_ratio

    assert (
        PROBLEMS[reduce_to_compound_ratio.id].template
        is template_reduce_to_compound_ratio
    )
