"""
``triangle_area_sine`` (Cambridge 0580 2025 Specimen P4 17). Numbers only.

The generator's answers are never trusted: the two sides and the area are read
off the card, and the angle found by bisection on the triangle's shoelace area
with its vertices placed on a grid, not by the memo's area rule; sin x is checked
against it. The memo's rounded answer is checked too, every mark is round-tripped
through the verifier, and the F1 predicate is exercised both ways.
"""

import math
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import pytest

from content.problems.triangle_area_sine import answers, triangle_area_sine
from content.scope.triangle_area_sine import triangle_area_sine_in_scope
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
from worksheets.templates.trigonometry import template_triangle_area_sine

_SEEDS = range(300)
_STEM = re.compile(r"sides of (\d+) cm and (\d+) cm.* area of this triangle is (\d+)")
_LAST = re.compile(r"= ([\d.]+)$")


def _eng():
    return Engine(
        registry=InMemoryRegistry({triangle_area_sine.id: triangle_area_sine})
    )


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(triangle_area_sine.id, seed=seed)
    return inst, template_triangle_area_sine(inst.params, conv=conv)


def _printed(card):
    return tuple(int(v) for v in _STEM.search(card.instruction).groups())


def _shoelace(a, b, x):
    pts = [(0.0, 0.0), (a, 0.0), (b * math.cos(x), b * math.sin(x))]
    return (
        abs(
            sum(
                x0 * y1 - x1 * y0
                for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=True)
            )
        )
        / 2
    )


def _solve(a, b, area):
    """sin x for the acute x whose triangle has that area, by bisection."""
    lo, hi = 0.0, math.pi / 2
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _shoelace(a, b, mid) < area else (lo, mid)
    return math.sin((lo + hi) / 2)


def _sf3(x):
    v = Decimal(x.numerator) / Decimal(x.denominator)
    return v.quantize(Decimal(1).scaleb(v.adjusted() - 2), rounding=ROUND_HALF_UP)


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        got = float(inst.params["sin_x"])
        assert got == pytest.approx(_solve(*_printed(card)), abs=1e-9), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        inst, card = _card(seed)
        a, b, area = _printed(card)
        got = _LAST.search(card.worked_steps[-1])
        assert got, (seed, card.worked_steps[-1])
        assert Decimal(got[1]) == _sf3(Fraction(2 * area, a * b)), seed
        # and that rounding is the solve's, not just the formula's
        assert abs(float(got[1]) - _solve(a, b, area)) <= 0.0005 * 1.0001, seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q17: sides 13 and 18 cm, area 50 cm² →
    # sin x = 0.427 (0.4273 to 0.4274)
    s = _solve(13, 18, 50)
    assert 0.4273 <= s <= 0.4274
    assert answers(13, 18, 50)["sin_x"] == Fraction(100, 234)


def _source():
    params = {"a": 13, "b": 18, "area": 50} | answers(13, 18, 50)
    return build_verifier_chain(triangle_area_sine.verifier_spec, params)


def _marks(verifier, *typed):
    steps = [SubmittedStep(a) for a in typed]
    return verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("0.427",), 2),
        (("0.4274",), 2),
        (("0.4273",), 2),
        (("0.43",), 0),
        (("0.428",), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    assert _marks(_source(), *typed) == marks


def test_every_draw_grades_its_rounded_answer_to_full_marks():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(triangle_area_sine.id, seed=seed)
        card = template_triangle_area_sine(inst.params, conv=CAMBRIDGE)
        a, b, area = _printed(card)
        typed = str(_sf3(Fraction(2 * area, a * b)))
        assert _marks(inst.verifier, typed) == 2, (seed, typed)


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [line for line in card.worked_steps if isinstance(line, MemoLine)]
    assert sum(line.engine for line in lines) == 2
    assert sum(line.hand for line in lines) == 0


def test_the_conventions_decide_the_decimal_mark():
    _, cam = _card(1, CAMBRIDGE)
    _, nsc = _card(1, NSC)
    assert "{,}" not in cam.worked_steps[-1]
    assert "{,}" in nsc.worked_steps[-1]


def test_the_figure_labels_both_sides_and_the_angle():
    _, card = _card(1)
    a, b, _ = _printed(card)
    assert f"{a} cm" in card.graph_svg
    assert f"{b} cm" in card.graph_svg
    assert "x°" in card.graph_svg


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(triangle_area_sine.id, seed=seed)
        assert triangle_area_sine_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"a": 4}, "outside 5 to 20"),
        ({"b": 21}, "outside 5 to 20"),
        ({"a": 13, "b": 18, "area": 118}, "sin x > 1"),
        ({"area": 0}, "not positive"),
        ({"area": 12.5}, "not a whole number"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(triangle_area_sine.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in triangle_area_sine_in_scope(bad))


def test_a_right_angle_is_kept():
    # area = ½ab exactly: sin x = 1, well-posed
    inst = _eng().instantiate(triangle_area_sine.id, seed=1)
    right = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, "a": 6, "b": 9, "area": 27}}
    )
    assert triangle_area_sine_in_scope(right) == []
    assert answers(6, 9, 27)["sin_x"] == 1


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[triangle_area_sine.id].template is template_triangle_area_sine
