"""
``map_bearing_back`` (Cambridge 0580 2025 Specimen P4 5). Numbers only.

The generator's answers are never trusted: the scale is read off the card and
the map is measured off its SVG (P and Q's centres, in the drawing's
millimetres), the way a student measures the printed page; the distance, the
bearing and the bearing back are worked out from those. Every mark is
round-tripped through the verifier, with answers typed at each edge of the
source's bands, and the F1 predicate is exercised both ways.
"""

import math
import re

import pytest
import sympy

from content.problems.map_bearing_back import answers, map_bearing_back
from content.scope.map_bearing_back import map_bearing_back_in_scope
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
from worksheets.grading import grade, read_value
from worksheets.templates.trigonometry import template_map_bearing_back

_SEEDS = range(300)
_SCALE = re.compile(r"scale of 1 cm to (\d+) km")
_DOT = re.compile(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="0.7"/>')
_SIZE = re.compile(
    r'width="([\d.]+)mm" height="([\d.]+)mm" viewBox="0 0 ([\d.]+) ([\d.]+)"'
)


def _eng():
    return Engine(registry=InMemoryRegistry({map_bearing_back.id: map_bearing_back}))


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(map_bearing_back.id, seed=seed)
    return inst, template_map_bearing_back(inst.params, conv=conv)


def _measure(card):
    """The scale, and PQ (mm) and the bearing of Q from P, measured off the map."""
    scale = int(_SCALE.search(card.instruction)[1])
    (px, py), (qx, qy) = ((float(x), float(y)) for x, y in _DOT.findall(card.graph_svg))
    length = math.hypot(qx - px, qy - py)
    # clockwise from north; the page's y grows downwards
    bearing = math.degrees(math.atan2(qx - px, -(qy - py))) % 360
    return scale, length, bearing


def _solve(card):
    scale, length, bearing = _measure(card)
    mm = round(length)
    b = round(bearing)
    return sympy.Rational(mm, 10) * scale, b, (b + 180) % 360


def _rate(params, typed):
    chain = build_verifier_chain(map_bearing_back.verifier_spec, params)
    return chain.rate(
        SolutionAttempt(steps=[SubmittedStep(read_value(t)) for t in typed])
    )


def _dec(q):
    return format(sympy.Float(q, 30), "f").rstrip("0").rstrip(".")


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        p = inst.params
        assert _solve(card) == (p["distance"], p["bearing"], p["back"]), seed


def test_the_map_measures_true_to_the_millimetre_and_the_degree():
    # the drawing's own error, well inside the student's band
    for seed in _SEEDS:
        inst, card = _card(seed)
        _, length, bearing = _measure(card)
        assert abs(length - inst.params["map_mm"]) < 0.02, seed
        assert abs(bearing - inst.params["bearing"]) < 0.05, seed


def test_the_map_is_drawn_in_millimetres_and_holds_everything():
    for seed in _SEEDS:
        _, card = _card(seed)
        w, h, vw, vh = (float(v) for v in _SIZE.search(card.graph_svg).groups())
        assert (w, h) == (vw, vh), seed  # one unit of the drawing is 1 mm
        xs = [float(v) for v in re.findall(r' x\d?="(-?[\d.]+)"', card.graph_svg)]
        ys = [float(v) for v in re.findall(r' y\d?="(-?[\d.]+)"', card.graph_svg)]
        assert min(xs) >= 0 and max(xs) <= w, seed
        assert min(ys) >= 0 and max(ys) <= h, seed
        # the north line, then Q's label, then the bar: each 10 mm clear of PQ's
        # foot, so the map never crowds its scale bar
        assert w <= 140, seed  # across a printed page


def test_the_scale_bar_counts_centimetres_in_the_scale():
    for seed in range(20):
        inst, card = _card(seed)
        k = inst.params["scale"]
        rects = re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="10"', card.graph_svg)
        assert len(rects) == 4, seed
        starts = [float(x) for x in rects]
        assert [b - a for a, b in zip(starts, starts[1:])] == [10.0] * 3, seed
        labels = re.findall(r'text-anchor="middle">(\d+)</text>', card.graph_svg)
        assert labels == [str(k * i) for i in range(5)], seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q5: 1 cm to 3 km, PQ 11.0 cm, bearing 119;
    # memo 32.7 to 33.3, 118 to 120, 298 to 300
    a = answers(scale=3, map_mm=110, bearing=119)
    assert a["distance"] == 33
    assert a["back"] == 299
    params = {"scale": 3, "map_mm": 110, "bearing": 119} | a
    assert _rate(params, ["32.7", "118", "298"]).marks_awarded == 4
    assert _rate(params, ["33.3", "120", "300"]).marks_awarded == 4
    assert _rate(params, ["32.6", "117", "297"]).marks_awarded == 0
    assert _rate(params, ["33.4", "121", "301"]).marks_awarded == 0


def test_every_band_edge_scores_and_just_past_it_does_not():
    # typed as a student types it, through the reader: the tolerance's hair keeps
    # an exact edge from being lost to binary rounding at any scale
    for seed in _SEEDS:
        p = _eng().instantiate(map_bearing_back.id, seed=seed).params
        d, t = p["distance"], p["distance_tolerance"]
        b, back = p["bearing"], p["back"]
        for dd, db in ((-1, -1), (1, 1)):
            edge = [_dec(d + dd * t), str(b + db), str(back + db)]
            assert _rate(p, edge).marks_awarded == 4, (seed, edge)
            past = [
                _dec(d + dd * (t + sympy.Rational(1, 100))),
                str(b + 2 * db),
                str(back + 2 * db),
            ]
            assert _rate(p, past).marks_awarded == 0, (seed, past)


def test_a_bearing_typed_with_its_degree_sign_scores():
    p = _eng().instantiate(map_bearing_back.id, seed=1).params
    typed = [_dec(p["distance"]), f"{p['bearing']:03d}°", f"{p['back']}°"]
    assert _rate(p, typed).marks_awarded == 4


def test_the_reveal_gives_the_distance_as_a_decimal():
    for seed in range(1, 41):
        p = _eng().instantiate(map_bearing_back.id, seed=seed).params
        out = grade(map_bearing_back.id, seed, [{"value": "0"}] * 3, reveal=True)
        shown = [s["expected_value"] for s in out["steps"]]
        assert shown == [_dec(p["distance"]), str(p["bearing"]), str(p["back"])]
        assert "/" not in shown[0], seed


def test_the_memo_shows_the_method_and_its_ticks():
    for seed in range(40):
        inst, card = _card(seed)
        p = inst.params
        memo = {sp.part: sp.memo_steps for sp in card.subparts}
        ticks = {
            part: sum(line.engine for line in lines if isinstance(line, MemoLine))
            for part, lines in memo.items()
        }
        assert ticks == {"distance": 1, "bearing": 1, "back": 2}, seed
        assert rf"= {_dec(p['distance'])}\ \text{{km}}" in memo["distance"][-1]
        assert f"{p['bearing']:03d}" in memo["bearing"][0]
        assert f"+ 180^\\circ = {p['back']:03d}" in memo["back"][1]


def test_the_memo_takes_the_conventions_decimal_mark():
    # a map length always has a tenths digit, so NSC writes a comma
    _, card = _card(0, conv=NSC)
    distance = next(sp for sp in card.subparts if sp.part == "distance")
    assert "{,}" in distance.memo_steps[0]


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        inst = _eng().instantiate(map_bearing_back.id, seed=seed)
        assert map_bearing_back_in_scope(inst) == [], seed


def _instance(**params):
    inst = _eng().instantiate(map_bearing_back.id, seed=1)
    base = {"scale": 3, "map_mm": 110, "bearing": 119}
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **base, **params}}
    )


@pytest.mark.parametrize(
    "params",
    [
        {"scale": 0},
        {"scale": 11},
        {"scale": 2.5},
        {"map_mm": 59},
        {"map_mm": 111},
        {"bearing": 90},
        {"bearing": 171},
        {"bearing": True},
    ],
)
def test_the_predicate_names_a_draw_out_of_scope(params):
    assert map_bearing_back_in_scope(_instance(**params))


def test_the_predicate_passes_the_source_numbers():
    assert map_bearing_back_in_scope(_instance()) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[map_bearing_back.id].template is template_map_bearing_back
