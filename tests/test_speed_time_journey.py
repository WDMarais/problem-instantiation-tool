"""
``speed_time_journey`` (Cambridge 0625 2026 May/June P42 1(a)): one speed-time
graph, the motion in three of its sections and the distance under its first part.
Numbers only.

The generator's answers are never trusted. Each asked section is classified from the
curve in the card's own SVG, between the lettered points, by how its height changes;
the distance is the speed summed over thin slices of the straight line to the
printed point. Every pick is marked by the engine, and the F1 predicate is exercised
both ways.
"""

import itertools
import re
from fractions import Fraction

import pytest

from content.problems.speed_time_journey import speed_time_journey
from content.scope.speed_time_journey import speed_time_journey_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from tests.physics_card import last_number, numbers, sf
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.physics_motion import template_speed_time_journey

_SEEDS = range(150)
P = speed_time_journey


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    return inst, template_speed_time_journey(inst.params, conv=CAMBRIDGE)


def _drawn(svg):
    """The curve's pixel points, up the page positive."""
    (points,) = re.findall(r'<polyline[^>]*points="([^"]+)"', svg)
    return [(float(x), -float(y)) for x, y in (q.split(",") for q in points.split())]


def _dots(svg):
    """The lettered points' pixel positions, left to right."""
    dots = re.findall(r'<circle[^>]*cx="([\d.]+)"[^>]*cy="([\d.]+)"', svg)
    return sorted((float(x), -float(y)) for x, y in dots)


def _classify(points) -> str:
    slopes = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in itertools.pairwise(points)]
    size = max(map(abs, slopes))
    if size < 1e-6:
        return "constant speed"
    word = "acceleration" if sum(slopes) > 0 else "deceleration"
    grow = abs(slopes[-1]) - abs(slopes[0])
    if abs(grow) < 0.15 * size:
        return f"constant {word}"
    return f"{'increasing' if grow > 0 else 'decreasing'} {word}"


def _solve(card):
    """The motion from A to B, C to D and D to E, read off the picture."""
    curve, dots = _drawn(card.graph_svg), _dots(card.graph_svg)
    assert len(dots) == 5
    out = []
    for i in (0, 2, 3):
        (x0, y0), (x1, y1) = dots[i], dots[i + 1]
        inside = [p for p in curve if x0 + 0.5 < p[0] < x1 - 0.5]
        out.append(_classify([(x0, y0), *inside, (x1, y1)]))
    return out


def _rate(inst, picks, distance):
    steps = [SubmittedStep(value=picks), SubmittedStep(value=distance)]
    return inst.verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_the_picks_and_the_distance_match_the_printed_graph(seed):
    inst, card = _card(seed)
    motion, distance = card.subparts
    html = motion.response.question_html("1(a)(i)")
    rows = re.findall(r'class="tap-row".*?</div></div>', html)
    assert [re.search(r"(\w) to (\w)", r).groups() for r in rows] == [
        ("A", "B"),
        ("C", "D"),
        ("D", "E"),
    ]
    want = _solve(card)
    options = [re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', r) for r in rows]
    for picks in itertools.product(*options):
        right = sum(p == w for p, w in zip(picks, want))
        assert _rate(inst, list(picks), "0") == right, (seed, picks)

    zero, t = numbers(distance.instruction)
    ticks = {int(n) for n in re.findall(r">(\d+)</text>", card.graph_svg)}
    assert zero == 0 and t in ticks
    v = max(ticks - {t}, default=t)
    slices = 1000
    d = sum(v * (i + Fraction(1, 2)) / slices * t / slices for i in range(slices))
    assert last_number(distance.memo_steps[-1]) == sf(d, 2)
    assert _rate(inst, [None] * 3, str(sf(d, 2))) == 2


def test_the_last_section_bends_every_way_and_the_vehicles_all_occur():
    drawn = [_card(s) for s in _SEEDS]
    assert {_solve(card)[2] for _, card in drawn} == {
        "increasing deceleration",  # the source's
        "constant deceleration",
        "decreasing deceleration",
    }
    assert {inst.params["vehicle"] for inst, _ in drawn} == {"car", "bus", "train"}


def test_the_stem_is_printed_once_and_the_ticks_add_up():
    _, card = _card(1)
    assert "graph" in card.instruction
    assert not any("graph" in sp.instruction for sp in card.subparts)
    assert [(sp.marks, sp.auto_marks) for sp in card.subparts] == [(3, 3), (2, 2)]
    for sp in card.subparts:
        assert sum(getattr(x, "engine", 0) for x in sp.memo_steps) == sp.marks


def test_every_draw_is_in_scope():
    for seed in range(300):
        assert speed_time_journey_in_scope(_eng().instantiate(P.id, seed=seed)) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {
        **params,
        "segments": [dict(s) for s in params["segments"]],
        "blanks": [dict(b) for b in params["blanks"]],
    }
    change(params, params["segments"], params["blanks"])
    return _eng().instantiate(P.id, params=params)


@pytest.mark.parametrize(
    "change",
    [
        lambda p, s, b: p.update(t=4),
        lambda p, s, b: p.update(v=12.5),
        lambda p, s, b: s[0].update(shape="steepening"),
        lambda p, s, b: s[0].update(v0=3),
        lambda p, s, b: s[1].update(shape="steepening"),
        lambda p, s, b: s[2].update(v1=s[2]["v0"] + 1),
        lambda p, s, b: s[2].update(t1=s[2]["t0"]),
        lambda p, s, b: s[3].update(v1=2),
        lambda p, s, b: s.pop(),
        lambda p, s, b: b[1].update(accepted=["at rest"]),
        lambda p, s, b: b[2].update(multi=True),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert speed_time_journey_in_scope(_broken(change)) != []
