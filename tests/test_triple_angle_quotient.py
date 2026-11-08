"""
triple_angle_quotient (2023 Nov P2 Q5.4): f 3x ± f x over 1 ± cos 2x or a second
such sum, simplified to one ratio. The answer is recomputed from what the card
prints — the expression is evaluated in floats at many angles and compared with
the printed ratio — and the copied-back quotient must not score. Numbers only.
"""

import math
import re

import pytest

from content.problems import triple_angle_quotient as module
from content.problems.triple_angle_quotient import triple_angle_quotient
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep


def _eng():
    return Engine(
        registry=InMemoryRegistry({triple_angle_quotient.id: triple_angle_quotient})
    )


def _all_params(n=200):
    eng = _eng()
    return [
        (seed, eng.instantiate(triple_angle_quotient.id, seed=seed).params)
        for seed in range(n)
    ]


_FN = {"sin": math.sin, "cos": math.cos, "tan": math.tan}


def _side_value(tex: str, x: float) -> float:
    """A printed side — terms like \\sin 3x, \\cos x, 1 joined by + and − — at x."""
    total = 0.0
    for sign, term in re.findall(r"(-?)\s*(\\\w+ \d?x|1)", tex.replace("+", " ")):
        if term == "1":
            v = 1.0
        else:
            fn, arg = term[1:].split(" ")
            v = _FN[fn]((int(arg[:-1]) if arg[:-1] else 1) * x)
        total += -v if sign else v
    return total


def _printed_quotient(display: str, x: float) -> float:
    num, den = re.fullmatch(r"\\dfrac\{(.*)\}\{(.*)\}", display).groups()
    return _side_value(num, x) / _side_value(den, x)


def _printed_answer(tex: str, x: float) -> float:
    k, fn, arg = re.fullmatch(r"= (-?\d*)\\(\w+) (2?x)", tex).groups()
    k = {"": 1, "-": -1}.get(k, None) or int(k)
    return k * _FN[fn]((2 if arg == "2x" else 1) * x)


def test_the_printed_ratio_equals_the_printed_quotient():
    from worksheets.templates.trigonometry import template_triple_angle_quotient

    xs = [math.radians(d) for d in range(1, 360, 7)]
    for seed, p in _all_params():
        card = template_triple_angle_quotient(p)
        for x in xs:
            try:
                q = _printed_quotient(card.display_math, x)
            except ZeroDivisionError:
                continue
            if abs(q) > 1e6 or abs(math.cos(2 * x)) < 1e-6:
                continue
            assert q == pytest.approx(
                _printed_answer(card.worked_steps[-1], x), abs=1e-6
            ), seed


def test_draws_reach_every_shape_in_the_pool():
    pool = {pair for d in module.POOL.values() for ps in d.values() for pair in ps}
    assert len(pool) == 14
    seen = {(p["num"], p["den"]) for _, p in _all_params(600)}
    assert seen == pool
    # the source's: (sin 3x + sin x)/(cos 2x + 1)
    assert (("sin", 1, 1), ("double", 1, 1)) in seen


def test_the_answer_scores_and_the_copied_back_quotient_does_not():
    from worksheets.templates.trigonometry import template_triple_angle_quotient

    eng = _eng()
    for seed, p in _all_params(40):
        inst = eng.instantiate(triple_angle_quotient.id, seed=seed)
        card = template_triple_angle_quotient(p)
        copied = (
            card.display_math.replace(r"\dfrac{", "(")
            .replace("}{", ")/(")
            .replace("}", ")")
        )
        copied = re.sub(
            r"\\(sin|cos) (\d?)x", lambda m: f"{m[1]}({m[2] or 1}*x)", copied
        )
        right = inst.verifier.rate(
            SolutionAttempt(steps=[SubmittedStep(str(p["answer"]))])
        )
        wrong = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(copied)]))
        assert right.marks_awarded == 1, seed
        assert wrong.marks_awarded == 0, (seed, copied)


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(60):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize("detail", ["full", "short"])
def test_the_card_shows_the_method(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_triple_angle_quotient

    for _, p in _all_params(60):
        card = template_triple_angle_quotient(p, detail=detail)
        steps = card.worked_steps
        assert len(steps) == (6 if detail == "full" else 1)
        if detail == "full":
            assert "(2x + x)" in steps[0] and "(2x - x)" in steps[0]
    tmpl = PROBLEMS[triple_angle_quotient.id].template
    assert tmpl is template_triple_angle_quotient
