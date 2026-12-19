"""
``prism_equilateral_surface`` (Cambridge 0580 2025 Specimen P4 19). Numbers only.

The generator's answers are never trusted: the side and the length are read off
the card, and the area recomputed from the prism's net laid out with
coordinates: three rectangles, and each end's area by the shoelace formula on
its vertices (0, 0), (s, 0), (s/2, s·√3/2) — not by the memo's sin 60°. The
memo's rounded answer is checked against it, every mark is round-tripped through
the verifier, and the F1 predicate is exercised both ways.
"""

import re
from decimal import ROUND_HALF_UP, Decimal

import pytest
import sympy

from content.problems.prism_equilateral_surface import (
    answers,
    prism_equilateral_surface,
)
from content.scope.prism_equilateral_surface import prism_equilateral_surface_in_scope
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
from worksheets.templates.trigonometry import template_prism_equilateral_surface

_SEEDS = range(300)
_STEM = re.compile(r"A prism is (\d+) cm long.* sides of (\d+) cm")
_LAST = re.compile(r"= ([\d.]+)\\ \\text\{cm\}\^2$")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {prism_equilateral_surface.id: prism_equilateral_surface}
        )
    )


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(prism_equilateral_surface.id, seed=seed)
    return inst, template_prism_equilateral_surface(inst.params, conv=conv)


def _printed(card):
    length, side = _STEM.search(card.instruction).groups()
    return int(side), int(length)


def _solve(side, length):
    """The net's area: three side-by-length rectangles and two ends, each end by
    the shoelace formula on its three vertices."""
    s = sympy.Integer(side)
    pts = [(0, 0), (s, 0), (s / 2, s * sympy.sqrt(3) / 2)]
    twice = sum(
        x0 * y1 - x1 * y0
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=True)
    )
    end = sympy.Abs(twice) / 2
    return sympy.expand(3 * s * length + 2 * end)


def _sf3(x):
    v = Decimal(str(sympy.N(x, 40)))
    return v.quantize(Decimal(1).scaleb(v.adjusted() - 2), rounding=ROUND_HALF_UP)


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert sympy.simplify(inst.params["area"] - _solve(*_printed(card))) == 0


def test_the_memo_ends_with_the_rounded_area():
    for seed in _SEEDS:
        _, card = _card(seed)
        got = _LAST.search(card.worked_steps[-1])
        assert got, (seed, card.worked_steps[-1])
        assert Decimal(got[1]) == _sf3(_solve(*_printed(card))), seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q19: side 6 cm, length 20 cm → 391
    # (391.1 to 391.2)
    area = _solve(6, 20)
    assert 391.1 <= float(area) <= 391.2
    assert _sf3(area) == Decimal("391")


def _source():
    params = {"side": 6, "length": 20} | answers(6, 20)
    return build_verifier_chain(prism_equilateral_surface.verifier_spec, params)


def _marks(verifier, *typed):
    steps = [SubmittedStep(a) for a in typed]
    return verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("391",), 4),
        (("391.2",), 4),
        (("391.1",), 4),
        (("360 + 18*sqrt(3)",), 4),
        # the rectangles alone, or one end left off
        (("360",), 0),
        (("376",), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    assert _marks(_source(), *typed) == marks


def test_every_draw_grades_its_rounded_area_to_full_marks():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(prism_equilateral_surface.id, seed=seed)
        card = template_prism_equilateral_surface(inst.params, conv=CAMBRIDGE)
        typed = str(_sf3(_solve(*_printed(card))))
        assert _marks(inst.verifier, typed) == 4, (seed, typed)


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [line for line in card.worked_steps if isinstance(line, MemoLine)]
    assert sum(line.engine for line in lines) == 4
    assert sum(line.hand for line in lines) == 0


def test_the_conventions_decide_the_decimal_mark():
    _, cam = _card(1, CAMBRIDGE)
    _, nsc = _card(1, NSC)
    assert "{,}" not in "".join(cam.worked_steps)
    assert "{,}" in "".join(nsc.worked_steps)


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(prism_equilateral_surface.id, seed=seed)
        assert prism_equilateral_surface_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"side": 1}, "outside 2 to 15"),
        ({"side": 16}, "outside 2 to 15"),
        ({"length": 4}, "outside 5 to 40"),
        ({"length": 41}, "outside 5 to 40"),
        ({"side": 6.5}, "not a whole number"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(prism_equilateral_surface.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in prism_equilateral_surface_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[prism_equilateral_surface.id].template
        is template_prism_equilateral_surface
    )
