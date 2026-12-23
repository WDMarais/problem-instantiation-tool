"""
``speed_time_motion_tap`` (0625 2026 May/June P42 1(a)(i)): pick the motion each
asked section of a speed-time graph shows.

The generator's answers are never trusted: each section is classified from the
points the graph draws (``speed_time_points``), by its first differences (the
speed rising, falling or level) and its second differences (the slope's size
growing or shrinking). Every pick is marked by the engine, a mark a section. The
F1 predicate is exercised both ways. Numbers only: the words are ours.
"""

import itertools
import re

import pytest

from content.problems.speed_time_motion_tap import speed_time_motion_tap
from content.scope.speed_time_motion_tap import speed_time_motion_tap_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.physics_recall import speed_time_points

_SEEDS = range(150)
P = speed_time_motion_tap
_SAMPLES = 24


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def _classify(points) -> str:
    """A section's motion from its drawn points."""
    speeds = [v for _, v in points]
    slopes = [b - a for a, b in zip(speeds, speeds[1:])]
    if all(abs(d) < 1e-9 for d in slopes):
        return "at rest" if abs(speeds[0]) < 1e-9 else "constant speed"
    word = "acceleration" if slopes[0] + slopes[-1] > 0 else "deceleration"
    grow = abs(slopes[-1]) - abs(slopes[0])
    if abs(grow) < 1e-9:
        return f"constant {word}"
    return f"{'increasing' if grow > 0 else 'decreasing'} {word}"


def _solve(params) -> list[str]:
    drawn = speed_time_points(params["segments"])
    sections = [drawn[k * _SAMPLES : (k + 1) * _SAMPLES + 1] for k in range(4)]
    return [_classify(sections[i]) for i in params["asked"]]


def _marks(inst, picks):
    attempt = SolutionAttempt(steps=[SubmittedStep(value=picks)])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("seed", _SEEDS)
def test_a_mark_for_each_section_matching_the_drawn_graph(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    card = _card(inst.params)
    want = _solve(inst.params)
    html = card.response.question_html("1(a)(i)")
    rows = re.findall(r'class="tap-row".*?</div></div>', html)
    options = [re.findall(r'class="tap-opt"[^>]*>([^<]*)</button>', r) for r in rows]
    for picks in itertools.product(*options):
        right = sum(p == w for p, w in zip(picks, want))
        assert _marks(inst, list(picks)) == right, (seed, picks)
    assert card.graph_svg and card.graph_svg.count("<text") >= 5


def test_the_source_motions_all_occur():
    # the source's three: a constant acceleration, a constant speed and an
    # increasing deceleration
    seen = set()
    for s in range(600):
        params = _eng().instantiate(P.id, seed=s).params
        seen.update(_solve(params))
    assert {
        "constant acceleration",
        "constant speed",
        "increasing deceleration",
    } <= seen
    assert len(seen) == 8


@pytest.mark.parametrize("seed", _SEEDS)
def test_every_draw_is_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert speed_time_motion_tap_in_scope(inst) == []


def _broken(change):
    params = _eng().instantiate(P.id, seed=1).params
    params = {
        **params,
        "segments": [dict(s) for s in params["segments"]],
        "blanks": [dict(b) for b in params["blanks"]],
    }
    change(params)
    return _eng().instantiate(P.id, params=params)


def _bend_the_flat(p):
    for seg in p["segments"]:
        seg.update(v1=seg["v0"], shape="steepening")


def _flip_first_asked_shape(p):
    seg = p["segments"][p["asked"][0]]
    seg.update(shape={"straight": "steepening"}.get(seg["shape"], "straight"))
    if seg["v0"] == seg["v1"]:
        seg.update(v1=seg["v0"] + 4)


@pytest.mark.parametrize(
    "change",
    [
        lambda p: p["segments"][0].update(v0=6),
        lambda p: p["segments"][2].update(t0=p["segments"][2]["t0"] + 1),
        lambda p: p["segments"][1].update(t1=p["segments"][1]["t0"]),
        _bend_the_flat,
        _flip_first_asked_shape,
        lambda p: p.update(asked=[2, 1, 0]),
        lambda p: p["blanks"][0].update(multi=True),
    ],
)
def test_ill_posed_draws_are_out_of_scope(change):
    assert speed_time_motion_tap_in_scope(_broken(change)) != []


def _rest_twice(p):
    """Rest, rest again, then away: B marks no change."""
    t = [0, 4, 8, 14, 20]
    v = [0, 0, 0, 10, 10]
    shapes = ["straight", "straight", "straight", "straight"]
    p["segments"] = [
        {"t0": t[i], "t1": t[i + 1], "v0": v[i], "v1": v[i + 1], "shape": shapes[i]}
        for i in range(4)
    ]


def test_a_point_where_nothing_changes_is_out_of_scope():
    problems = speed_time_motion_tap_in_scope(_broken(_rest_twice))
    assert any("same motion" in m for m in problems)


def test_neighbouring_sections_differ_as_drawn():
    """Read from the drawn points, no two joined sections show one motion."""
    for s in range(1, 301):
        params = _eng().instantiate(P.id, seed=s).params
        pts = speed_time_points(params["segments"])
        shown = [
            _classify(pts[i * _SAMPLES : (i + 1) * _SAMPLES + 1]) for i in range(4)
        ]
        assert all(a != b for a, b in itertools.pairwise(shown)), (s, shown)
