"""
``decay_curve_draw`` (0625 2026 May/June P42 9(a)(ii)): sketch a decay curve.

The mass, the half-life and the time axis are read again off the printed question,
and both figures off their SVG: the setup gives the axes and nothing of the answer,
and the model's curve is checked against the halving law, worked out here. Each
memo pair is checked to lie on it. The F1 predicate is exercised both ways.
Numbers only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.decay_curve_draw import decay_curve_draw
from content.scope.decay_curve_draw import decay_curve_draw_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from render.decay_curve import DecayCurveError, decay_curve_svg
from tests.physics_card import numbers

_SEEDS = range(100)
P = decay_curve_draw


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(seed):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(_eng().instantiate(P.id, seed=seed).params)


def _printed(card) -> tuple[float, float, float]:
    """The starting mass, the half-life and the time asked about, as printed (the
    isotope's own number is prose, outside the maths)."""
    maths = " ; ".join(re.findall(r"\$([^$]+)\$", card.instruction))
    mass, life, span = map(float, numbers(maths))
    return mass, life, span


def _labels(svg: str) -> list[tuple[float, float, str]]:
    found = re.findall(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*>([^<]*)</text>', svg)
    return [(float(x), float(y), s.replace("\u00a0", "")) for x, y, s in found]


def _axes(svg: str) -> tuple[float, float, float]:
    """The pixel x of the mass axis, and the y and the right end of the time axis."""
    x1, y1, x2, y2 = map(
        float,
        re.search(
            r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"'
            r' stroke="#333333"',
            svg,
        ).groups(),
    )
    assert y1 == y2
    return x1, y1, x2


def _curve(svg: str) -> list[tuple[float, float]]:
    runs = re.findall(r'<polyline points="([^"]+)" fill="none" stroke="#2563EB"', svg)
    assert len(runs) == 1, "one unbroken curve"
    return [tuple(map(float, p.split(","))) for p in runs[0].split()]


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_setup_gives_the_start_and_the_time_axis_and_nothing_more(seed):
    card = _card(seed)
    mass, _, span = _printed(card)
    values = sorted(float(s) for _, _, s in _labels(card.graph_svg) if s[0].isdigit())
    assert values == sorted([0, 0, mass, span])
    assert "#2563EB" not in card.graph_svg and "<circle" not in card.graph_svg


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_model_curve_halves_every_half_life(seed):
    card = _card(seed)
    mass, life, span = _printed(card)
    x0, y0, x_end = _axes(card.memo_svg)
    curve = _curve(card.memo_svg)
    # the starting mass is where its own label's level is: the curve's first point
    per_unit = (y0 - curve[0][1]) / mass
    assert curve[0][0] == x0 and curve[-1][0] == pytest.approx(x_end, abs=0.1)
    for x, y in curve:
        t = (x - x0) / (x_end - x0) * span
        assert (y0 - y) == pytest.approx(per_unit * mass * 0.5 ** (t / life), abs=0.3)
    assert all(b[1] > a[1] for a, b in itertools.pairwise(curve))  # falls throughout
    assert curve[-1][1] < y0 - 5  # and visibly never reaches the axis


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_model_labels_its_points_on_both_axes_clear_of_each_other(seed):
    card = _card(seed)
    mass, life, span = _printed(card)
    x0, y0, x_end = _axes(card.memo_svg)
    labels = _labels(card.memo_svg)
    under = sorted((x, s) for x, y, s in labels if y > y0 + 5 and s[0].isdigit())
    assert [float(s) for _, s in under] == [0, life, 2 * life, span]
    for x, s in under:
        assert (x - x0) / (x_end - x0) * span == pytest.approx(float(s), abs=30)
    for (a, s), (b, t) in itertools.pairwise(under):
        assert b - a > 0.29 * 12.5 * (len(s) + len(t) + 2)  # half of each, and a gap
    beside = {float(s) for x, _, s in labels if x < x0 and s[0].isdigit()}
    assert beside == {0, mass / 4, mass / 2, mass}


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_value_the_memo_gives_is_on_the_curve(seed):
    card = _card(seed)
    mass, life, _ = _printed(card)
    halving, start, axis, pair = card.worked_steps
    nums = [float(n) for n in numbers(halving)]
    assert nums == [life, mass, mass / 2, life, mass / 4, 2 * life]
    assert [float(n) for n in numbers(re.sub("<[^>]+>", "", start))] == [mass]
    assert "never" in axis
    m1, t1, m2, t2 = (float(n) for n in numbers(re.sub("<[^>]+>", "", pair)))
    for m, t in ((m1, t1), (m2, t2)):
        assert m == pytest.approx(mass * 0.5 ** (t / life))


def test_a_mark_per_point_the_drawing_makes():
    inst = _eng().instantiate(P.id, seed=1)
    for n in range(4):
        for ticks in itertools.combinations(range(3), n):
            attempt = SolutionAttempt(steps=[SubmittedStep(value=list(ticks))])
            assert inst.verifier.rate(attempt).marks_awarded == n


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    assert decay_curve_draw_in_scope(_eng().instantiate(P.id, seed=seed)) == []


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p.update(amount=0),
        lambda p: p.update(amount=p["amount"] + 2),  # not the points' mass
        lambda p: p.update(half_life=5000),  # nor their half-life
        lambda p: p.update(setting="meteorite"),
        lambda p: p.update(span=11400),  # the second half-life at the axis's end
        lambda p: p.update(points=[p["points"][1], p["points"][0], p["points"][2]]),
        lambda p: p.update(points=p["points"] + [p["points"][0]]),
        lambda p: p["points"][2].update(points=["One point is labelled."]),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {**params, "points": [dict(g) for g in params["points"]]}
    change(params)
    assert decay_curve_draw_in_scope(_eng().instantiate(P.id, params=params)) != []


@pytest.mark.parametrize("args", [(0, 5, 20), (16, 0, 20), (16, 10, 20)])
def test_a_figure_that_can_t_be_drawn_is_refused(args):
    with pytest.raises(DecayCurveError):
        decay_curve_svg(*args, ("t", "m"))
