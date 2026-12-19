"""
``cyclic_quad_tangent_proportion`` (2025 November P2 11.2): a cyclic quad WVZR,
RW and ZV produced to P, Q on RZ produced with PQ ∥ WV, E on WV produced and ZQ,
the tangent QS; five hand-marked riders.

Nothing is engine-graded, so there is no answer to recompute; instead every
rider's claim is measured on every drawn figure (lengths, products and angles from
the coordinates), so a figure the riders are false of can't be drawn. The F1
predicate is exercised both ways. Numbers only.
"""

import copy
import functools
import math
import types

import pytest

from content.problems.cyclic_quad_tangent_proportion import (
    cyclic_quad_tangent_proportion,
    layout,
)
from content.scope.cyclic_quad_tangent_proportion import (
    cyclic_quad_tangent_proportion_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(200)
_ID = cyclic_quad_tangent_proportion.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: cyclic_quad_tangent_proportion}))


@functools.cache
def _all_params():
    eng = _eng()
    return [(s, eng.instantiate(_ID, seed=s).params) for s in _SEEDS]


def _angle(pt, v, a, b):
    (vx, vy), (ax, ay), (bx, by) = pt[v], pt[a], pt[b]
    t = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
    return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))


def _riders_hold(pt):
    """Each rider's claim, measured on the drawn points."""

    def d(seg):
        return math.dist(pt[seg[0]], pt[seg[1]])

    close = functools.partial(math.isclose, rel_tol=1e-9)
    return {
        "length": close(d("PR"), d("PW") * d("QR") / d("QE")),
        # the given of the second rider is true of the figure: Q common, QP̂Z = R̂
        "given": close(_angle(pt, "P", "Q", "Z"), _angle(pt, "R", "Q", "P")),
        "square": close(d("PQ") ** 2, d("RQ") * d("QZ")),
        "similar": close(_angle(pt, "S", "Q", "Z"), _angle(pt, "R", "Q", "S"))
        and close(d("QS") / d("QR"), d("QZ") / d("QS")),
        "equal": close(d("PQ"), d("QS")),
        "combined": close(d("PW"), d("QE") * d("PZ") / math.sqrt(d("QR") * d("QZ"))),
    }


def test_every_rider_holds_on_every_drawn_figure():
    for seed, p in _all_params():
        held = _riders_hold(p["pts"])
        assert all(held.values()), (seed, held)


def test_the_source_shape_is_drawable_and_in_scope():
    # 2025 November P2 Q11.2: the figure's W, V, Z, R near 127°, 176°, 204°, 0°
    pts = layout(127, 176, 204, 0)
    assert all(_riders_hold(pts).values())
    p = copy.deepcopy(dict(_all_params())[3])
    p.update(w=127, v=176, z=204, r=0, pts=pts)
    reasons = cyclic_quad_tangent_proportion_in_scope(types.SimpleNamespace(params=p))
    assert reasons == []


def test_draws_vary_every_choice():
    ps = [p for _, p in _all_params()]
    assert len({(p["w"], p["v"], p["z"], p["r"]) for p in ps}) > 190
    assert len({p["labels"]["W"] for p in ps}) == 5
    assert {p["pose"]["reflect"] for p in ps} == {True, False}


def test_nothing_is_engine_graded():
    assert cyclic_quad_tangent_proportion.verifier_spec == []


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = cyclic_quad_tangent_proportion_in_scope(
            types.SimpleNamespace(params=p)
        )
        assert reasons == [], (seed, reasons)


def _why(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    pts = changes.pop("pts", None)
    if pts:
        p["pts"].update(pts)
    p.update(changes)
    return cyclic_quad_tangent_proportion_in_scope(types.SimpleNamespace(params=p))


def _at(w, v, z, r):
    return {"pts": layout(w, v, z, r)}


@pytest.mark.parametrize(
    "change, match",
    [
        ({"labels": dict(zip("WVZRPQES", "ABCDEFGO"))}, "eight distinct"),
        ({"labels": dict(zip("WVZRPQES", "ABCDEFGA"))}, "eight distinct"),
        ({"pts": {"S": (0.0, -0.9)}}, "not on the circle"),
        ({"pts": {"S": (0.0, 1.0)}}, "in that order"),
        ({"pts": {"E": (-5.0, -5.0)}}, "between"),
        ({"pts": {"Q": (-3.0, -0.5)}}, "parallel"),
        (_at(125, 180, 215, -20), "numbered angles"),  # Q̂₂ about 11°
        (_at(110, 170, 210, 15), "more than 3,2 radii"),
        (_at(140, 175, 196, -15), "under 0,25"),
    ],
)
def test_predicate_rejects_an_ill_posed_figure(change, match):
    reasons = _why(**change)
    assert any(match in why for why in reasons), reasons


def test_predicate_rejects_a_secant_for_the_tangent():
    p = dict(_all_params())[3]
    sx, sy = p["pts"]["S"]
    t = math.atan2(sy, sx) + 0.15
    reasons = _why(pts={"S": (math.cos(t), math.sin(t))})
    assert any("tangent" in w for w in reasons), reasons


def test_template_builds_five_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_cyclic_quad_tangent_proportion,
    )

    for detail in ("full", "short"):
        for _, p in _all_params()[:20]:
            card = template_cyclic_quad_tangent_proportion(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [2, 1, 3, 3, 4]
            assert all(sp.memo_steps for sp in card.subparts)
            assert card.graph_svg
    assert PROBLEMS[_ID].template is template_cyclic_quad_tangent_proportion
