"""
``circle_perpendicular_tangents`` (2024 November P2 Q4): a circle with a general
centre, the diameter PL, the tangent at P, R a quarter turn round, and the angle at L.

The generator's answers are never trusted: ``_solve`` works every graded value out
from what the card prints (M, P, R's y, the sign of d), with plain fractions and
``math.atan``, not through the ops. Every mark is round-tripped through the verifier,
and the F1 predicate is exercised both ways. Source numbers only.
"""

import math
import types
from fractions import Fraction

import pytest

from content.problems.circle_perpendicular_tangents import (
    circle_perpendicular_tangents,
)
from content.scope.circle_perpendicular_tangents import (
    circle_perpendicular_tangents_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [s["param_key"] for s in circle_perpendicular_tangents.verifier_spec]
_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {circle_perpendicular_tangents.id: circle_perpendicular_tangents}
        )
    )


def _incl(m: Fraction) -> float:
    theta = math.degrees(math.atan(m))
    return round(theta + 180 if theta < 0 else theta, 2)


def _solve(a, b, px, py, ry, d_positive) -> dict:
    """Every graded value from the printed givens."""
    r_sq = (px - a) ** 2 + (py - b) ** 2
    half = math.isqrt(r_sq - (ry - b) ** 2)  # y = y_R: x = a ± half
    d = a + half if d_positive else a - half
    lx, ly = 2 * a - px, 2 * b - py
    m_mp = Fraction(py - b, px - a)
    m_pl = Fraction(py - ly, px - lx)
    m_rl = Fraction(ry - ly, d - lx)
    m_rm = Fraction(ry - b, d - a)
    t1, t2 = _incl(m_pl), _incl(m_rl)
    raw = abs(t1 - t2)
    return {
        "L_x": lx,
        "L_y": ly,
        "m_MP": m_mp,
        "tangent_m": -1 / m_mp,
        "tangent_c": py + px / m_mp,
        "radius_sq": r_sq,
        "m_PL": m_pl,
        "incl_PL": t1,
        "m_RL": m_rl,
        "incl_RL": t2,
        "angle_L": round(raw if raw <= 90 else 180 - raw, 2),
        "m_RM": m_rm,
        "m_RT": -1 / m_rm,
        "d": d,
    }


def _solve_params(p) -> dict:
    return _solve(p["a"], p["b"], p["P_x"], p["P_y"], p["R_y"], p["d_shown"] > 0)


def _same(got, want) -> bool:
    if isinstance(want, float):
        return math.isclose(float(got), want, abs_tol=1e-9)
    return (
        Fraction(int(got.p), int(got.q)) == want if hasattr(got, "q") else (got == want)
    )


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(circle_perpendicular_tangents.id, seed=seed).params
        want = _solve_params(p)
        assert want["d"] == p["d_shown"], seed  # the printed d is R's
        for key in _KEYS:
            assert _same(p[key], want[key]), (seed, key, p[key], want[key])


def test_the_source_numbers_reproduce_its_answers():
    # 2024 November P2 Q4, numbers only: M(1; 3), P(3; 9), R(d; 1) with d > 0
    got = _solve(1, 3, 3, 9, 1, True)
    assert (got["L_x"], got["L_y"]) == (-1, -3)
    assert (got["m_MP"], got["tangent_m"], got["tangent_c"]) == (
        3,
        Fraction(-1, 3),
        10,
    )
    assert got["radius_sq"] == 40 and got["d"] == 7
    assert (got["incl_PL"], got["incl_RL"], got["angle_L"]) == (71.57, 26.57, 45.0)
    assert (got["m_RM"], got["m_RT"]) == (Fraction(-1, 3), 3)
    # and the generator's own construction reaches it: u, v = 2, 6, the turn −1
    from content.problems import circle_perpendicular_tangents as mod

    params = _source()
    assert mod.model(params).answers()["angle_L"] == 45.0
    assert params["d_shown"] == 7 and params["R_y"] == 1


def test_the_angle_at_l_is_always_45():
    # numbers only: the chord PR subtends 90° at M, so L̂ = 45° on every draw. The
    # variety is in the inclinations
    eng = _eng()
    ps = [
        eng.instantiate(circle_perpendicular_tangents.id, seed=s).params for s in _SEEDS
    ]
    assert {p["angle_L"] for p in ps} == {45.0}
    assert len({(p["incl_PL"], p["incl_RL"]) for p in ps}) > 50


def test_draws_exercise_variety():
    eng = _eng()
    ps = [
        eng.instantiate(circle_perpendicular_tangents.id, seed=s).params for s in _SEEDS
    ]
    assert len({(p["a"], p["b"]) for p in ps}) > 40
    assert len({(abs(p["u"]), abs(p["v"])) for p in ps}) > 20
    assert {p["turn"] for p in ps} == {1, -1}
    assert {p["d_shown"] > 0 for p in ps} == {True, False}
    assert len({p["radius_sq"] for p in ps}) == 15  # every |u| ≠ |v| pair


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(circle_perpendicular_tangents.id, seed=seed))
        assert r.marks_awarded == 13 == r.marks_possible, seed
    inst = eng.instantiate(circle_perpendicular_tangents.id, seed=3)
    p = inst.params
    # the tangent's gradient left as the radius's: that mark only
    assert _rate(inst, {"tangent_m": p["m_MP"]}).marks_awarded == 12
    # L̂ given as the obtuse angle between the lines
    assert _rate(inst, {"angle_L": 135}).marks_awarded == 12
    # an inclination within the memo's rounding still earns its mark
    assert _rate(inst, {"incl_PL": p["incl_PL"] + 0.01}).marks_awarded == 13


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(circle_perpendicular_tangents.id, seed=seed)
        assert circle_perpendicular_tangents_in_scope(inst) == [], seed


def _source(**changes):
    """The source's figure as params, through the generator's own replay."""
    from collections import defaultdict

    from content.problems import circle_perpendicular_tangents as mod
    from problem_instantiation_tool.model import ProblemModel, replay

    drawn = dict(a=1, b=3, u=2, v=6, turn=-1, P_x=3, P_y=9, P_r_sq=40, R_y=1, d_shown=7)
    drawn.update(changes)
    blank = ProblemModel("x", mod._givens(drawn), mod._asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, mod.OPS)}


def _in_scope(params):
    return circle_perpendicular_tangents_in_scope(types.SimpleNamespace(params=params))


def test_predicate_accepts_the_source_figure():
    assert _in_scope(_source()) == []


def test_predicate_rejects_r_not_a_quarter_turn_from_p():
    # numbers only: R(−5; 1) is on the circle but MR is not ⊥ MP (d < 0 printed)
    reasons = _in_scope({**_source(), "d_shown": -5})
    assert any("perpendicular" in r for r in reasons)


def test_predicate_rejects_a_sign_that_does_not_pick_r():
    # numbers only: both roots of y = 1 are a ± 6; with a = 7 they are 1 and 13,
    # both positive, so "d > 0" picks neither alone
    p = {**_source(), "a": 7, "P_x": 9, "d_shown": 13}
    assert any("each side" in r for r in _in_scope(p))


def test_predicate_rejects_l_on_the_x_axis():
    # numbers only: M(1; 6), P(3; 12) puts L at (−1; 0)
    p = {**_source(), "b": 6, "P_y": 12, "R_y": 4}
    assert any("L is on the x-axis" in r for r in _in_scope(p))


def test_template_builds_six_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.analytic_geometry import (
        template_circle_perpendicular_tangents,
    )

    entry = PROBLEMS[circle_perpendicular_tangents.id]
    assert entry.template is template_circle_perpendicular_tangents
    card = template_circle_perpendicular_tangents(_source())
    assert [(sp.part, sp.marks, sp.auto_marks) for sp in card.subparts] == [
        ("diameter_end", 2, 2),
        ("tangent", 4, 3),
        ("equation", 4, 1),
        ("d", 2, 0),
        ("angle_l", 5, 5),
        ("perp", 3, 2),
    ]
    assert card.graph_svg


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.circle_perpendicular_tangents import model

    return model(_eng().instantiate(circle_perpendicular_tangents.id, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in circle_perpendicular_tangents.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == [
        "diameter_end",
        "tangent",
        "equation",
        "d",
        "angle_l",
        "perp",
    ]
    for a in m.asks:
        assert list(a.answers) == by_part.get(a.key, []), a.key


def test_every_named_move_input_resolves():
    for seed in range(40):
        m = _model(seed)
        known = set(m.givens)
        for ask in m.asks:
            known |= set(ask.givens)
            for move in ask.moves:
                for value in move.inputs.values():
                    names = value if isinstance(value, tuple) else (value,)
                    for name in names:
                        if isinstance(name, str):
                            assert name in known, (seed, ask.key, move.op, name)
                known |= set(move.results)


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.circle_perpendicular_tangents import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_a_wrong_l_is_followed_through_to_the_angle():
    # numbers only: L slipped by one unit in x. LP and LR are worked honestly from
    # it, so their gradients and inclinations earn follow-through; the radius and
    # tangent parts don't read L and stay correct
    from content.problems.circle_perpendicular_tangents import OPS
    from problem_instantiation_tool.model import check

    for seed in range(30):
        m = _model(seed)
        ans = m.answers()
        lx, ly = ans["L_x"] + 1, ans["L_y"]
        p, r = m.givens["P"], (m.givens["d_shown"], m.givens["R_y"])
        if lx in (p[0], r[0]):
            continue  # the slipped L sits straight below P or R: no gradient
        typed = dict(ans)
        typed["L_x"] = lx
        typed["m_PL"] = Fraction(p[1] - ly, p[0] - lx)
        typed["m_RL"] = Fraction(r[1] - ly, r[0] - lx)
        typed["incl_PL"] = _incl(typed["m_PL"])
        typed["incl_RL"] = _incl(typed["m_RL"])
        raw = abs(typed["incl_PL"] - typed["incl_RL"])
        typed["angle_L"] = round(raw if raw <= 90 else 180 - raw, 2)
        import sympy

        typed = {
            k: sympy.Rational(v.numerator, v.denominator)
            if isinstance(v, Fraction)
            else v
            for k, v in typed.items()
        }
        status = {v.name: v.status for v in check(m, OPS, typed)}
        assert status["L_x"] == "wrong" and status["L_y"] == "correct", seed
        for key in ("m_PL", "m_RL", "incl_PL", "incl_RL"):
            assert status[key] in ("follow_through", "correct"), (seed, key)
        for key in ("m_MP", "tangent_m", "tangent_c", "radius_sq", "m_RM", "m_RT"):
            assert status[key] == "correct", (seed, key)


def test_an_unworkable_figure_raises():
    import sympy

    from content.steps.circle import NotTwoPointsError

    x, y = sympy.symbols("x y")
    from content.problems.circle_perpendicular_tangents import OPS

    with pytest.raises(NotTwoPointsError):  # y = 10 misses x² + y² = 40
        OPS["meets_line"](circle=x**2 + y**2 - 40, m=0, c=10)
