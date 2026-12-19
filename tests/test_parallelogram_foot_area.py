"""
``parallelogram_foot_area`` (2025 Nov P2 3): a triangle PQR by its vertices; QR's
length, gradient, inclination and equation, the fourth vertex S of the
parallelogram PQRS, the foot T of the perpendicular from P to QR, and the area.

The generator's answers are never trusted: everything is recomputed here in floats
from the printed vertices, the foot by projecting P onto QR (not by equating
lines, as the generator does) and the area as a cross product. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import copy
import functools
import math
import types
from collections import defaultdict

import pytest
import sympy

from content.problems import parallelogram_foot_area as module
from content.problems.parallelogram_foot_area import parallelogram_foot_area
from content.scope.parallelogram_foot_area import parallelogram_foot_area_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in parallelogram_foot_area.verifier_spec]
_x = sympy.Symbol("x")


def _eng():
    return Engine(
        registry=InMemoryRegistry({parallelogram_foot_area.id: parallelogram_foot_area})
    )


@functools.cache
def _all_params():
    eng = _eng()
    return [
        (s, eng.instantiate(parallelogram_foot_area.id, seed=s).params) for s in _SEEDS
    ]


def _solve(P, Q, R):
    """The answers recomputed from the vertices, by vectors."""
    (px, py), (qx, qy), (rx, ry) = P, Q, R
    dx, dy = rx - qx, ry - qy
    d2 = dx * dx + dy * dy
    lam = (dx * (px - qx) + dy * (py - qy)) / d2
    tx, ty = qx + lam * dx, qy + lam * dy
    cross = abs(dx * (py - qy) - dy * (px - qx))
    m = dy / dx
    return {
        "QR": math.sqrt(d2),
        "m_QR": m,
        "theta": math.degrees(math.atan2(dy, dx)) % 180,
        "line_QR": (m, qy - m * qx),
        "S_x": px + dx,
        "S_y": py + dy,
        "m_PT": -dx / dy,
        "line_PT": (-dx / dy, py + dx / dy * px),
        "T_x": tx,
        "T_y": ty,
        "PT": cross / math.sqrt(d2),
        "area": cross,
    }


def _check(p, want, label):
    for key in _KEYS:
        if key.startswith("line_"):
            line = sympy.sympify(p[key])
            slope, c = want[key]
            assert float(line.diff(_x)) == pytest.approx(slope), (label, key)
            assert float(line.subs(_x, 0)) == pytest.approx(c), (label, key)
        else:
            tol = 0.006 if key == "theta" else 1e-9
            assert float(p[key]) == pytest.approx(want[key], abs=tol), (label, key)


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        _check(p, _solve(p["P"], p["Q"], p["R"]), seed)


def test_the_source_numbers_reproduce_its_answers():
    # 2025 Nov P2 Q3: P(−1; 8), Q(−4; −6), R(12; 2) give QR = 8√5, m = ½,
    # θ = 26,57°, y = ½x − 4, S(15; 16), m_PT = −2, y = −2x + 6, T(4; −2),
    # PT = 5√5 and an area of 200
    drawn = {"P": (-1, 8), "Q": (-4, -6), "R": (12, 2)}
    blank = ProblemModel(
        "parallelogram_foot_area",
        drawn,
        module._asks(defaultdict(lambda: None)),
    )
    got = replay(blank, module.OPS)
    assert got["QR"] == 8 * sympy.sqrt(5)
    assert got["m_QR"] == sympy.Rational(1, 2)
    assert got["theta"] == 26.57
    assert sympy.expand(got["line_QR"] - (_x / 2 - 4)) == 0
    assert (got["S_x"], got["S_y"]) == (15, 16)
    assert got["m_PT"] == -2
    assert sympy.expand(got["line_PT"] - (-2 * _x + 6)) == 0
    assert (got["T_x"], got["T_y"]) == (4, -2)
    assert got["PT"] == 5 * sympy.sqrt(5)
    assert got["area"] == 200


def test_draws_vary_the_direction_the_foot_and_the_sign():
    ps = [p for _, p in _all_params()]
    assert len({p["m_QR"] for p in ps}) >= 10
    assert any(p["m_QR"] < 0 for p in ps) and any(p["m_QR"] > 0 for p in ps)
    # the foot at QR's midpoint (PQ = PR, the source's case) is one t in s − 1
    mids = sum(
        2 * p["T_x"] == p["Q"][0] + p["R"][0] and 2 * p["T_y"] == p["Q"][1] + p["R"][1]
        for p in ps
    )
    assert 0 < mids < len(ps) / 2
    assert any(sympy.sympify(p["c_QR"]).q != 1 for p in ps)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(parallelogram_foot_area.id, seed=seed))
        assert r.marks_awarded == 12 == r.marks_possible, seed
    inst = eng.instantiate(parallelogram_foot_area.id, seed=0)
    p = inst.params
    # the gradient written upside down
    assert _rate(inst, {"m_QR": 1 / p["m_QR"]}).marks_awarded == 11
    # the area of the triangle, not the parallelogram
    assert _rate(inst, {"area": p["area"] / 2}).marks_awarded == 11


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in parallelogram_foot_area.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in _all_params()[:20]:
        m = module.model(p)
        assert [a.key for a in m.asks] == list(by_part), seed
        for a in m.asks:
            assert list(a.answers) == by_part[a.key], (seed, a.key)


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = parallelogram_foot_area_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], seed


def _figure(P, Q, R):
    """A figure's params as the generator would store them, by replaying the model
    on the given vertices (bypassing the draw's own checks)."""
    drawn = {"P": P, "Q": Q, "R": R}
    blank = ProblemModel(
        "parallelogram_foot_area", drawn, module._asks(defaultdict(lambda: None))
    )
    return types.SimpleNamespace(params={**drawn, **replay(blank, module.OPS)})


def test_predicate_rejects_a_foot_outside_the_segment():
    # P sits above Q's far side: the foot falls on QR produced, not on QR
    reasons = parallelogram_foot_area_in_scope(_figure((-3, 4), (0, 0), (4, 2)))
    assert any("not between Q and R" in why for why in reasons), reasons


def test_predicate_rejects_a_whole_length():
    # QR along (3; 4): QR = 5, nothing to leave in surd form
    reasons = parallelogram_foot_area_in_scope(_figure((-4, 3), (0, 0), (6, 8)))
    assert any("not a surd" in why for why in reasons), reasons


def test_predicate_rejects_a_wrong_foot():
    p = copy.deepcopy(dict(_all_params())[3])
    p["T_x"] += 1
    reasons = parallelogram_foot_area_in_scope(types.SimpleNamespace(params=p))
    assert any("T_x disagrees" in why for why in reasons), reasons


def test_predicate_rejects_a_horizontal_side():
    p = copy.deepcopy(dict(_all_params())[3])
    p["R"] = (p["R"][0], p["Q"][1])
    reasons = parallelogram_foot_area_in_scope(types.SimpleNamespace(params=p))
    assert any("vertical or horizontal" in why for why in reasons), reasons


def test_template_builds_seven_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.analytic_geometry import (
        template_parallelogram_foot_area,
    )

    for detail in ("full", "short"):
        for _, p in _all_params()[:30]:
            card = template_parallelogram_foot_area(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [2, 2, 2, 2, 2, 5, 3]
            assert [sp.auto_marks for sp in card.subparts] == [1, 1, 1, 1, 2, 4, 2]
            assert all(sp.memo_steps for sp in card.subparts)
            assert card.graph_svg
    assert (
        PROBLEMS[parallelogram_foot_area.id].template
        is template_parallelogram_foot_area
    )
