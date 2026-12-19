"""
``speed_time_decelerate`` (Cambridge 0580 2025 Specimen P4 9). Numbers only.

The generator's answers are never trusted: v, t1 and t2 are read off the figure's
axis numbers, the polyline is checked to pass through them, and the deceleration
and distance are recomputed from those (a gradient, and the area as a trapezium,
not the memo's rectangle plus triangle). Every mark is round-tripped through the
verifier, and the F1 predicate is exercised both ways.
"""

import re
from fractions import Fraction

import pytest
import sympy

from content.problems.speed_time_decelerate import speed_time_decelerate
from content.scope.speed_time_decelerate import speed_time_decelerate_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.functions import (
    speed_time_svg,
    template_speed_time_decelerate,
)

_SEEDS = range(200)
_TEXT = re.compile(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>(-?\d+)</text>')
_POLY = re.compile(r'<polyline points="([^"]+)"')


def _eng():
    return Engine(
        registry=InMemoryRegistry({speed_time_decelerate.id: speed_time_decelerate})
    )


def _card(seed):
    p = _eng().instantiate(speed_time_decelerate.id, seed=seed).params
    return p, template_speed_time_decelerate(p, conv=CAMBRIDGE)


def _read(svg: str) -> tuple[int, int, int]:
    """v, t1, t2 from the figure: the numbered ticks, and the polyline's corners
    sitting on them."""
    ticks = [(float(x), float(y), int(n)) for x, y, n in _TEXT.findall(svg)]
    below = max(y for _, y, _ in ticks)  # the time axis's numbers sit lowest
    times = {x: n for x, y, n in ticks if y == below}
    speeds = {y: n for x, y, n in ticks if y != below}
    (start, corner, end) = [
        tuple(map(float, pt.split(","))) for pt in _POLY.search(svg)[1].split()
    ]
    assert start[1] == corner[1], "the first part is not level"
    t1, t2 = times[corner[0]], times[end[0]]
    (v,) = [n for y, n in speeds.items() if abs(y - 3 - corner[1]) < 0.01]
    assert end[1] > corner[1]
    return v, t1, t2


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        p, card = _card(seed)
        v, t1, t2 = _read(card.graph_svg)
        assert Fraction(v, t2 - t1) == Fraction(str(p["decel"])), seed
        assert Fraction(t1 + t2, 2) * v == p["distance"], seed  # a trapezium


def test_the_card_prints_the_figures_times():
    for seed in range(40):
        p, card = _card(seed)
        _, t1, t2 = _read(card.graph_svg)
        assert f"{t2} seconds" in card.instruction, seed
        assert f"between {t1} and {t2} seconds" in card.subparts[0].instruction


def test_the_memo_prints_the_graded_values():
    for seed in _SEEDS:
        p, card = _card(seed)
        decel, distance = card.subparts
        assert sympy.latex(p["decel"]) in decel.memo_steps[0], seed
        assert f"= {p['cruise']}" in distance.memo_steps[1], seed
        assert distance.memo_steps[-1].endswith(rf"= {p['distance']}\ \text{{m}}")


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q9: 8 m/s for 10 s, at rest at 13 s → 8/3, 92
    v, t1, t2 = _read(speed_time_svg(8, 10, 13))
    assert (v, t1, t2) == (8, 10, 13)
    assert Fraction(v, t2 - t1) == Fraction(8, 3)
    assert Fraction(t1 + t2, 2) * v == 92


def test_whole_and_fractional_decelerations_both_occur():
    eng = _eng()
    kinds = {
        eng.instantiate(speed_time_decelerate.id, seed=s).params["decel"].is_Integer
        for s in _SEEDS
    }
    assert kinds == {True, False}


def _rate(inst, *answers):
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


def _fractional(eng):
    for seed in range(500):
        inst = eng.instantiate(speed_time_decelerate.id, seed=seed)
        if not inst.params["decel"].is_Integer:
            return inst
    raise AssertionError("no fractional deceleration in 500 seeds")


def test_marks_round_trip_through_the_verifier():
    inst = _fractional(_eng())
    p = inst.params
    assert _rate(inst, str(p["decel"]), "0", str(p["distance"])) == 3
    # a 3 sf decimal for the deceleration
    assert _rate(inst, f"{float(p['decel']):.3g}", "0", "0") == 1
    # M1 for the rectangle alone
    assert _rate(inst, "0", str(p["cruise"]), str(p["distance"] + 1)) == 1
    assert _rate(inst, "0", "0", "0") == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(speed_time_decelerate.id, seed=seed)
        assert speed_time_decelerate_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"v": 3}, "outside 4 to 20"),
        ({"t1": 4, "t2": 8}, "not 5 to 20"),
        ({"t1": 10, "t2": 19}, "not 2 to 8"),
        ({"v": 5, "t1": 10, "t2": 13}, "not whole"),
        ({"v": 7.5}, "not integers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(speed_time_decelerate.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in speed_time_decelerate_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[speed_time_decelerate.id].template is template_speed_time_decelerate
