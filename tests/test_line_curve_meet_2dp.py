"""
``line_curve_meet_2dp`` (Cambridge 0580 2025 Specimen P4 24). Numbers only.

The generator's answers are never trusted: the line and the curve are read off
the card's instruction and the points found by sympy's own solve. Every mark is
round-tripped through the verifier, typed as a student types it, and the F1
predicate is exercised both ways.
"""

import re

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.problems.line_curve_meet_2dp import answers, line_curve_meet_2dp
from content.scope.line_curve_meet_2dp import line_curve_meet_2dp_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain, rounded_text
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.grading import read_value
from worksheets.templates.algebra import template_line_curve_meet_2dp

_SEEDS = range(300)
_X = sympy.Symbol("x")
_STEM = re.compile(r"The line \$y = ([^$]+)\$ and the curve \$y = ([^$]+)\$")
_SOURCE = {"m": 2, "k": 1, "p": 3, "q": -4}


def _eng():
    return Engine(
        registry=InMemoryRegistry({line_curve_meet_2dp.id: line_curve_meet_2dp})
    )


def _card(seed):
    inst = _eng().instantiate(line_curve_meet_2dp.id, seed=seed)
    return inst, template_line_curve_meet_2dp(inst.params, conv=CAMBRIDGE)


def _parse(tex):
    tr = standard_transformations + (implicit_multiplication_application,)
    return parse_expr(tex.replace("^", "**"), transformations=tr, local_dict={"x": _X})


def _solve(card):
    """The two points from the printed line and curve: solve curve = line."""
    line, curve = (_parse(s) for s in _STEM.search(card.instruction).groups())
    xs = sorted(sympy.solve(sympy.Eq(curve, line), _X), key=lambda r: float(r))
    return [(x, line.subs(_X, x)) for x in xs]


def _same(a, b):
    return sympy.N(a - b, 30) == 0


def _dp2(v):
    return rounded_text(v, ("dp", 2))


def _rate(params, *typed):
    chain = build_verifier_chain(line_curve_meet_2dp.verifier_spec, params)
    steps = [SubmittedStep(read_value(t)) for t in typed]
    return chain.rate(SolutionAttempt(steps=steps))


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        p = inst.params
        (xa, ya), (xb, yb) = _solve(card)
        assert all(
            _same(u, v)
            for u, v in ((xa, p["xa"]), (ya, p["ya"]), (xb, p["xb"]), (yb, p["yb"]))
        ), seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q24: line 2, 1; curve 3, -4;
    # memo (-2.79, -4.58) and (1.79, 4.58); B4 for the x values alone
    params = _SOURCE | answers(**_SOURCE)
    assert [_dp2(params[k]) for k in ("xa", "ya", "xb", "yb")] == [
        "-2.79",
        "-4.58",
        "1.79",
        "4.58",
    ]
    assert _rate(params, "-2.79", "-4.58", "1.79", "4.58").marks_awarded == 6
    assert _rate(params, "-2.79", "-4.6", "1.79", "4.6").marks_awarded == 4
    assert _rate(params, "-2.791", "-4.583", "1.791", "4.583").marks_awarded == 6
    assert _rate(params, "-2.8", "-4.58", "1.8", "4.58").marks_awarded == 2


def test_every_answer_to_2dp_scores_and_a_slip_does_not():
    for seed in _SEEDS:
        p = _eng().instantiate(line_curve_meet_2dp.id, seed=seed).params
        typed = [_dp2(p[k]) for k in ("xa", "ya", "xb", "yb")]
        assert _rate(p, *typed).marks_awarded == 6, seed
        off = [str(sympy.Rational(t) + sympy.Rational(1, 10)) for t in typed]
        assert _rate(p, *off).marks_awarded == 0, seed


def test_the_memo_shows_the_method_and_ticks_six_marks():
    for seed in range(40):
        inst, card = _card(seed)
        p = inst.params
        lines = card.worked_steps
        assert [line.engine for line in lines if isinstance(line, MemoLine)] == [4, 2]
        assert lines[1].endswith("= 0")
        assert rf"\sqrt{{{p['disc']}}}" in lines[2], seed
        for k in ("xa", "ya", "xb", "yb"):
            v = p[k]
            shown = _dp2(v) if not _same(v, sympy.Rational(_dp2(v))) else None
            if shown is not None:
                assert shown in lines[-1], (seed, k)


def test_the_short_memo_keeps_the_answers():
    inst = _eng().instantiate(line_curve_meet_2dp.id, seed=1)
    full = template_line_curve_meet_2dp(inst.params, conv=CAMBRIDGE)
    short = template_line_curve_meet_2dp(inst.params, "short", conv=CAMBRIDGE)
    assert short.worked_steps == full.worked_steps[-2:]


def test_an_exact_root_prints_exactly():
    # x^2 + x - 2 = 0: roots -2 and 1, the points (-2, -3) and (1, 3)
    params = {"m": 2, "k": 1, "p": 3, "q": -1} | answers(2, 1, 3, -1)
    card = template_line_curve_meet_2dp(params, conv=CAMBRIDGE)
    assert "(-2, -3)" in card.worked_steps[-1]
    assert "(1, 3)" in card.worked_steps[-1]
    assert _rate(params, "-2", "-3", "1", "3").marks_awarded == 6


def test_a_level_line_prints_as_a_number():
    params = {"m": 0, "k": 4, "p": 0, "q": -5} | answers(0, 4, 0, -5)
    card = template_line_curve_meet_2dp(params, conv=CAMBRIDGE)
    assert "The line $y = 4$" in card.instruction
    (xa, ya), (xb, yb) = _solve(card)
    assert _same(ya, 4) and _same(yb, 4) and _same(xa, -3) and _same(xb, 3)


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        inst = _eng().instantiate(line_curve_meet_2dp.id, seed=seed)
        assert line_curve_meet_2dp_in_scope(inst) == [], seed


def _instance(**params):
    inst = _eng().instantiate(line_curve_meet_2dp.id, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **_SOURCE, **params}}
    )


@pytest.mark.parametrize(
    "params",
    [
        {"m": 4},
        {"m": -4},
        {"k": 6},
        {"p": -6},
        {"q": 10},
        {"q": 2.0},
        {"m": True},
        {"m": 0, "k": 0, "p": 0, "q": 0},  # touches at the origin
        {"m": 0, "k": 0, "p": 0, "q": 5},  # misses
    ],
)
def test_the_predicate_names_a_draw_out_of_scope(params):
    assert line_curve_meet_2dp_in_scope(_instance(**params))


def test_the_predicate_passes_the_source_numbers():
    assert line_curve_meet_2dp_in_scope(_instance()) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[line_curve_meet_2dp.id].template is template_line_curve_meet_2dp
