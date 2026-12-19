"""
``triangle_construct_sss`` (Cambridge 0580 2025 Specimen P4 2). Numbers only.

Wholly hand-marked, so there is no answer to recompute; what is checked instead
is the drawing a marker marks against. The lengths are read off the card, the
memo's construction is measured off its SVG (in the drawing's millimetres) and
must give a triangle with those sides, its arcs on the right circles; the
printed figure must show PQ alone, to size, in a space that holds every
construction. The F1 predicate is exercised both ways.
"""

import math
import re

import pytest

from content.problems.triangle_construct_sss import (
    is_triangle,
    triangle_construct_sss,
)
from content.scope.triangle_construct_sss import triangle_construct_sss_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import ProblemInstance
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.euclidean_geometry import template_triangle_construct_sss

_SEEDS = range(300)
_PQ = re.compile(r"\$PQ\$, (\d+)\scm long")
_OTHERS = re.compile(r"\$QR = (\d+)\$\scm and \$PR = (\d+)\$\scm")
_LINE = re.compile(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"')
_ARC = re.compile(
    r'<path d="M([\d.]+),([\d.]+) A([\d.]+),[\d.]+ 0 0 1 ([\d.]+),([\d.]+)"'
)
_SIZE = re.compile(
    r'width="([\d.]+)mm" height="([\d.]+)mm" viewBox="0 0 ([\d.]+) ([\d.]+)"'
)


def _eng():
    return Engine(
        registry=InMemoryRegistry({triangle_construct_sss.id: triangle_construct_sss})
    )


def _card(seed):
    inst = _eng().instantiate(triangle_construct_sss.id, seed=seed)
    return inst, template_triangle_construct_sss(inst.params, conv=CAMBRIDGE)


def _printed(card):
    pq = int(_PQ.search(card.instruction)[1])
    qr, pr = (int(v) for v in _OTHERS.search(card.instruction).groups())
    return pq, qr, pr


def _lines(svg):
    return [tuple(float(v) for v in m) for m in _LINE.findall(svg)]


def test_the_printed_figure_is_pq_alone_upright_and_to_size():
    for seed in _SEEDS:
        _, card = _card(seed)
        pq, _, _ = _printed(card)
        (lines,) = [_lines(card.graph_svg)]
        assert len(lines) == 1, seed
        x1, y1, x2, y2 = lines[0]
        assert x1 == x2 and y2 > y1, seed  # upright, P at the top
        assert abs((y2 - y1) - 10 * pq) < 0.02, seed
        assert "<path" not in card.graph_svg, seed  # no arcs give R away


def test_the_memo_constructs_the_triangle_with_the_printed_sides():
    for seed in _SEEDS:
        _, card = _card(seed)
        pq, qr, pr = _printed(card)
        svg = card.memo_svg
        (px, py, qx, qy), (p2x, p2y, rx, ry), (q2x, q2y, r2x, r2y) = _lines(svg)
        assert (p2x, p2y, q2x, q2y) == (px, py, qx, qy), seed
        assert (rx, ry) == (r2x, r2y), seed
        assert abs(math.dist((px, py), (qx, qy)) - 10 * pq) < 0.02, seed
        assert abs(math.dist((px, py), (rx, ry)) - 10 * pr) < 0.05, seed
        assert abs(math.dist((qx, qy), (rx, ry)) - 10 * qr) < 0.05, seed
        assert rx > px, seed  # R on the right, where the space is


def test_each_arc_lies_on_its_circle_and_crosses_r():
    for seed in _SEEDS:
        _, card = _card(seed)
        pq, qr, pr = _printed(card)
        svg = card.memo_svg
        (px, py, qx, qy), (_, _, rx, ry), _ = _lines(svg)
        arcs = [tuple(float(v) for v in m) for m in _ARC.findall(svg)]
        assert len(arcs) == 2, seed
        for (x1, y1, r, x2, y2), (cx, cy), cm in zip(
            arcs, ((qx, qy), (px, py)), (qr, pr), strict=True
        ):
            assert abs(r - 10 * cm) < 0.02, seed
            for x, y in ((x1, y1), (x2, y2)):
                assert abs(math.dist((x, y), (cx, cy)) - 10 * cm) < 0.05, seed
            # R lies on the arc between its ends
            assert math.dist((x1, y1), (rx, ry)) < math.dist((x1, y1), (x2, y2))
            assert math.dist((x2, y2), (rx, ry)) < math.dist((x1, y1), (x2, y2))


def test_the_drawing_space_is_the_same_for_every_draw_and_holds_it_all():
    sizes = set()
    for seed in _SEEDS:
        _, card = _card(seed)
        for svg in (card.graph_svg, card.memo_svg):
            w, h, vw, vh = (float(v) for v in _SIZE.search(svg).groups())
            assert (w, h) == (vw, vh), seed  # one unit is 1 mm
            sizes.add((w, h))
            nums = [float(v) for v in re.findall(r' [xy]\d?="([\d.]+)"', svg)]
            assert all(0 <= v for v in nums), seed
            xs = [float(v) for v in re.findall(r' x\d?="([\d.]+)"', svg)]
            ys = [float(v) for v in re.findall(r' y\d?="([\d.]+)"', svg)]
            assert max(xs) <= w and max(ys) <= h, seed
    assert len(sizes) == 1
    ((w, h),) = sizes
    assert w <= 170 and h <= 250  # an A4 page's printable space


def test_the_memo_ticks_two_hand_marks_and_no_engine_marks():
    assert triangle_construct_sss.verifier_spec == []
    for seed in range(20):
        _, card = _card(seed)
        assert card.subparts is None, seed
        for steps in (card.worked_steps, _short(seed).worked_steps):
            lines = [ln for ln in steps if isinstance(ln, MemoLine)]
            assert sum(ln.hand for ln in lines) == 2, seed
            assert sum(ln.engine for ln in lines) == 0, seed


def _short(seed):
    inst = _eng().instantiate(triangle_construct_sss.id, seed=seed)
    return template_triangle_construct_sss(inst.params, "short", conv=CAMBRIDGE)


def test_the_source_numbers_are_drawable():
    # Cambridge 0580 2025 Specimen P4 Q2: QR 10 cm, PR 11 cm
    for pq in range(6, 11):
        assert is_triangle(pq, 10, 11)
        assert triangle_construct_sss_in_scope(_instance(pq=pq, qr=10, pr=11)) == []


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        inst = _eng().instantiate(triangle_construct_sss.id, seed=seed)
        assert triangle_construct_sss_in_scope(inst) == [], seed


def _instance(**params):
    inst = _eng().instantiate(triangle_construct_sss.id, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **params}}
    )


@pytest.mark.parametrize(
    "params",
    [
        {"pq": 5},
        {"pq": 11},
        {"qr": 4},
        {"pr": 13},
        {"pr": 7.5},
        {"qr": True},
        {"pq": 6, "qr": 5, "pr": 11},  # flat: 6 + 5 = 11
        {"pq": 6, "qr": 5, "pr": 12},  # no triangle
    ],
)
def test_the_predicate_names_a_draw_out_of_scope(params):
    assert triangle_construct_sss_in_scope(_instance(**params))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[triangle_construct_sss.id].template is (
        template_triangle_construct_sss
    )
