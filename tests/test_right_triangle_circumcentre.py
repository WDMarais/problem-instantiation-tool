"""
right_triangle_circumcentre (2023 Nov P2 3): the triangle LSN, right-angled at L,
by its vertices; θ the inclination of SN. Its side, gradient, inclination, angle at
N, parallel through L, area, circumcentre and angle at the centre.

The generator's answers are never trusted: they are recomputed from the three
printed vertices by other routes. The angles come from vectors through atan2 and
acos rather than from tan⁻¹ of gradients; the area from the cross product rather
than the legs; P by solving the two perpendicular bisectors rather than as the
midpoint of SN; and LP̂S from the vectors P→L and P→S rather than as twice LN̂S.
Every mark is round-tripped through the verifier, and the F1 predicate is
exercised both ways. Numbers only.
"""

import math
import types
from collections import defaultdict

import sympy

from content.problems import right_triangle_circumcentre as module
from content.problems.right_triangle_circumcentre import right_triangle_circumcentre
from content.scope.right_triangle_circumcentre import (
    right_triangle_circumcentre_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_X = sympy.Symbol("x")
_KEYS = [
    "SL",
    "m_SN",
    "theta",
    "m_LN",
    "angle_N",
    "par_line",
    "LN",
    "area",
    "P_x",
    "P_y",
    "angle_P",
]


def _all(n=200):
    eng = Engine(
        registry=InMemoryRegistry(
            {right_triangle_circumcentre.id: right_triangle_circumcentre}
        )
    )
    return [
        (s, eng.instantiate(right_triangle_circumcentre.id, seed=s)) for s in range(n)
    ]


def _vec_angle(at, p, q) -> float:
    """The angle p-at-q, in degrees, from the dot product."""
    u = (p[0] - at[0], p[1] - at[1])
    v = (q[0] - at[0], q[1] - at[1])
    cos = (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def _solve(p) -> dict:
    L, S, N = p["L"], p["S"], p["N"]
    dx, dy = N[0] - S[0], N[1] - S[1]
    # P from the bisectors of SL and LN: |P−L|² = |P−S|² = |P−N|², two linear
    # equations in P's coordinates
    px, py = sympy.symbols("px py")
    eqs = [
        sympy.expand(
            (px - a) ** 2 + (py - b) ** 2 - (px - L[0]) ** 2 - (py - L[1]) ** 2
        )
        for a, b in (S, N)
    ]
    sol = sympy.solve(eqs, (px, py), dict=True)[0]
    P = (sol[px], sol[py])
    cross = (S[0] - L[0]) * (N[1] - L[1]) - (S[1] - L[1]) * (N[0] - L[0])
    return {
        "SL": math.dist(S, L),
        "m_SN": sympy.Rational(dy, dx),
        "theta": math.degrees(math.atan2(dy, dx)) % 180,
        "m_LN": sympy.Rational(N[1] - L[1], N[0] - L[0]),
        "angle_N": _vec_angle(N, L, S),
        "area": abs(cross) / 2,
        "LN": math.dist(L, N),
        "P": P,
        "angle_P": _vec_angle((float(P[0]), float(P[1])), L, S),
    }


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        ind = _solve(p)
        assert math.isclose(float(p["SL"]), ind["SL"]), seed
        assert math.isclose(float(p["LN"]), ind["LN"]), seed
        assert p["m_SN"] == ind["m_SN"] and p["m_LN"] == ind["m_LN"], seed
        assert math.isclose(float(p["area"]), ind["area"]), seed
        assert (p["P_x"], p["P_y"]) == ind["P"], seed
        # the angles, to the memo's 2 dp (LN̂S and LP̂S carry rounded inclinations)
        for key in ("theta", "angle_N", "angle_P"):
            assert abs(p[key] - ind[key]) < 0.05, (seed, key, p[key], ind[key])
        # the parallel line passes through L with SN's gradient
        line = p["par_line"]
        assert sympy.diff(line, _X) == ind["m_SN"], seed
        assert line.subs(_X, p["L"][0]) == p["L"][1], seed


def _results(L, S, N) -> dict:
    blank = ProblemModel(
        "right_triangle_circumcentre",
        {"L": L, "S": S, "N": N},
        module._asks(defaultdict(lambda: None)),
    )
    return replay(blank, module.OPS)


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P2 Q3: L(−4; 1), S(4; 5), N(−2; −3)
    r = _results((-4, 1), (4, 5), (-2, -3))
    assert r["SL"] == 4 * sympy.sqrt(5)
    assert r["m_SN"] == sympy.Rational(4, 3)
    assert r["theta"] == 53.13
    assert r["m_LN"] == -2 and r["incl_LN"] == 116.57
    assert r["angle_N"] == 63.44
    assert r["par_line"] == sympy.Rational(4, 3) * _X + sympy.Rational(19, 3)
    assert r["LN"] == 2 * sympy.sqrt(5) and r["area"] == 20
    assert (r["P_x"], r["P_y"]) == (1, 1)
    # the source gives 126,87° from the exact angle; twice the printed 63,44° is
    # 126,88°, inside the grading tolerance
    assert abs(r["angle_P"] - 126.87) < 0.05


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    # θ acute and obtuse
    assert {p["theta"] < 90 for p in ps} == {True, False}
    # the inclinations' difference acute (LN̂S directly) and obtuse (its supplement)
    assert {abs(p["theta"] - p["incl_LN"]) <= 90 for p in ps} == {True, False}
    # P a lattice point and a half-integer point
    assert {p["P_x"].q == 1 and p["P_y"].q == 1 for p in ps} == {True, False}
    # SL a bare surd (√10) and one with a factor out (4√5)
    assert {isinstance(p["SL"], sympy.Mul) for p in ps} == {True, False}
    # S on either side of L's turn: N a quarter turn either way from S
    turns = {
        (p["S"][0] - p["L"][0]) * (p["N"][1] - p["L"][1])
        - (p["S"][1] - p["L"][1]) * (p["N"][0] - p["L"][0])
        > 0
        for p in ps
    }
    assert turns == {True, False}


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(20):
        p = inst.params
        full = _rate(inst)
        assert full.marks_awarded == 11 == full.marks_possible, seed
        slips = {
            "SL": p["SL"] ** 2,
            "m_SN": -p["m_SN"],
            "theta": 180 - p["theta"],
            "m_LN": -1 / p["m_LN"],
            "angle_N": p["angle_N"] + 10,
            "par_line": p["par_line"] + 1,
            "LN": p["LN"] ** 2,
            "area": p["area"] * 2,
            "P_x": p["P_x"] + 1,
            "P_y": p["P_y"] - 1,
            "angle_P": p["angle_N"],
        }
        for key, wrong in slips.items():
            got = _rate(inst, {key: wrong}).marks_awarded
            assert got == 10, (seed, key, wrong, p[key])


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert right_triangle_circumcentre_in_scope(inst) == [], seed


def _fake(L, S, N):
    return types.SimpleNamespace(params={"L": L, "S": S, "N": N})


def test_predicate_accepts_the_source_construction():
    assert right_triangle_circumcentre_in_scope(_fake((-4, 1), (4, 5), (-2, -3))) == []


def test_predicate_rejects_an_angle_at_l_that_is_not_right():
    assert right_triangle_circumcentre_in_scope(_fake((-4, 1), (4, 5), (-2, -2)))


def test_predicate_rejects_an_upright_sn():
    # L(0; 0), S(2; 2), N(2; −2): right-angled at L, SN vertical
    assert right_triangle_circumcentre_in_scope(_fake((0, 0), (2, 2), (2, -2)))


def test_predicate_rejects_a_level_leg():
    # L(0; 0), S(3; 0), N(0; 3): LN upright
    assert right_triangle_circumcentre_in_scope(_fake((0, 0), (3, 0), (0, 3)))


def test_predicate_rejects_a_vertex_off_the_diagram():
    assert right_triangle_circumcentre_in_scope(_fake((-4, 1), (12, 9), (-2, -3)))


def test_the_card_prints_the_vertices_and_the_method():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.analytic_geometry import (
        template_right_triangle_circumcentre,
    )

    for _, inst in _all(60):
        p = inst.params
        card = template_right_triangle_circumcentre(p)
        for name in ("L", "S", "N"):
            x, y = p[name]
            assert f"${name}({x};{y})$" in card.instruction
        lens = [len(sp.memo_steps) for sp in card.subparts]
        obtuse_gap = abs(p["theta"] - p["incl_LN"]) > 90
        assert lens == [2, 2, 2, 4 + obtuse_gap, 3, 4, 2, 2], lens
        assert card.graph_svg and "<svg" in card.graph_svg
    assert (
        PROBLEMS[right_triangle_circumcentre.id].template
        is template_right_triangle_circumcentre
    )
