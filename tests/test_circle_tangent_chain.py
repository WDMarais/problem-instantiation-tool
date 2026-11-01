"""
Analytical geometry — ``circle_tangent_chain`` (P2 Q4).

Answers are checked against independent reconstructions from the raw inputs: the
tangent/radius perpendicularity, the x-intercept D and DM, the point C on the
tangent, the parallelogram S = E − M + C, the inside/outside comparison, and the
angle ÊTM — the last computed at the T-vertex of ΔEMT (via T's actual
coordinates), not the generator's isosceles shortcut.
"""

from __future__ import annotations

import math
import random
from collections import Counter
from fractions import Fraction

import sympy

from content.problems.circle_tangent_chain import (
    _BY_TAN,
    _generate,
    _instance,
    problem,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep


def _params(seed):
    return _generate(random.Random(seed))


def test_E_on_circle_and_tangent_perpendicular_through_E():
    for seed in range(150):
        p = _params(seed)
        a, ex, ey = p["a"], p["ex"], p["ey"]
        assert (ex - a) ** 2 + ey**2 == p["radius"] ** 2 == p["radius_sq"]
        m_me = sympy.Rational(ey, ex - a)
        assert p["tangent_gradient"] * m_me == -1  # tangent ⊥ radius
        assert p["tangent_gradient"] * ex + p["tangent_c"] == ey  # through E


def test_D_and_DM():
    for seed in range(150):
        p = _params(seed)
        assert p["tangent_gradient"] * p["d_x"] + p["tangent_c"] == 0  # D on tangent
        assert p["answer_DM"] == abs(sympy.Integer(p["a"]) - p["d_x"])


def test_p_and_parallelogram_S():
    for seed in range(150):
        p = _params(seed)
        cx, pp = p["cx"], int(p["answer_p"])
        assert p["tangent_gradient"] * cx + p["tangent_c"] == pp  # C on tangent
        # S = E - M + C
        assert int(p["answer_Sx"]) == p["ex"] - p["a"] + cx
        assert int(p["answer_Sy"]) == p["ey"] + pp
        assert int(p["answer_Sx"]) < 0  # the x_S < 0 branch


def test_region_matches_distance_comparison():
    for seed in range(200):
        p = _params(seed)
        ms2 = (p["a"] - int(p["answer_Sx"])) ** 2 + int(p["answer_Sy"]) ** 2
        assert p["answer_MS"] ** 2 == ms2
        outside = ms2 > p["r_new"] ** 2
        assert p["answer_region"] == ("outside" if outside else "inside")
        assert abs(ms2 - p["r_new"] ** 2) >= 3  # comparison stays off the boundary


def test_angle_etm_via_triangle_vertex():
    for seed in range(200):
        p = _params(seed)
        a, ex, ey, cx, pp = p["a"], p["ex"], p["ey"], p["cx"], int(p["answer_p"])
        r = p["radius"]
        # T = M + R·(C − M)/|C − M|  (MT is a radius produced toward C)
        wx, wy = cx - a, pp
        wlen = math.hypot(wx, wy)
        tx, ty = a + r * wx / wlen, r * wy / wlen
        # angle at T in triangle E-T-M, from the two edge vectors
        e_t = (ex - tx, ey - ty)
        m_t = (a - tx, 0 - ty)
        cos_t = (e_t[0] * m_t[0] + e_t[1] * m_t[1]) / (
            math.hypot(*e_t) * math.hypot(*m_t)
        )
        angle = math.degrees(math.acos(max(-1.0, min(1.0, cos_t))))
        assert abs(angle - p["answer_angle_etm"]) < 0.05, seed


def test_variety():
    seen = set()
    for s in range(300):
        p = _params(s)
        seen.add((p["radius"], p["a"], p["dx"], p["dy"], p["cx"], p["delta"]))
    assert len(seen) >= 40


def test_angle_etm_is_not_one_of_a_few_whole_number_tangents():
    # on one radius-5 circle, tan EM̂C was always a whole number and ÊTM one of
    # three angles; mixed radii put it on multiples of 1/2 and 1/3 as well, and
    # drawing the tangent evenly keeps 45° (tan 1, reached on every circle) from
    # dominating
    draws = [_params(s) for s in range(300)]
    assert {p["radius"] for p in draws} == {5, 10, 13, 15}
    angles = Counter(p["answer_angle_etm"] for p in draws)
    assert len(angles) >= 10
    assert max(angles.values()) <= 0.15 * len(draws)


def test_both_regions_occur():
    regions = {_params(s)["answer_region"] for s in range(200)}
    assert regions == {"inside", "outside"}


_KEYS = [
    "answer_angle_cem",
    "tangent_gradient",
    "tangent_c",
    "answer_DM",
    "answer_Sx",
    "answer_Sy",
    "answer_MS",
    "answer_region",
    "answer_angle_etm",
]


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def test_verifier_grades_all_eleven():
    eng = Engine(registry=InMemoryRegistry({problem.id: problem}))
    for seed in range(40):
        inst = eng.instantiate(problem.id, seed=seed)
        p = inst.params
        r = _rate(inst, *(p[k] for k in _KEYS))
        assert r.marks_awarded == 11 and r.is_correct, seed


def test_wrong_region_and_angle_lose_only_their_marks():
    eng = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = eng.instantiate(problem.id, seed=2)
    p = inst.params
    answers = [p[k] for k in _KEYS]
    flip = "inside" if p["answer_region"] == "outside" else "outside"
    answers[7] = flip  # wrong region (worth 1)
    answers[8] = p["answer_angle_etm"] + 10  # wrong angle (worth 2)
    r = _rate(inst, *answers)
    assert r.marks_awarded == 11 - 3 and not r.is_correct


def test_source_instance_is_one_of_the_draws():
    # NSC 2025 M/J P2 Q4: (x−3)²+y²=25, E(−1;3), tangent 4x/3+13/3, p=−5,
    # S(−11;−2), MS=10√2, ÊTM≈58.28°. C(−7;p) is 2 steps from E on a g = 1
    # circle, so tan EM̂C = 2 — one of the drawn tangents.
    assert (3, 4, 2) in _BY_TAN[Fraction(2)]
    p = _instance(3, -4, 3, -7, 5)
    assert p is not None
    assert p["radius"] == 5
    assert p["tangent_gradient"] == sympy.Rational(4, 3)
    assert p["tangent_c"] == sympy.Rational(13, 3)
    assert p["answer_DM"] == sympy.Rational(25, 4)
    assert int(p["answer_p"]) == -5
    assert (int(p["answer_Sx"]), int(p["answer_Sy"])) == (-11, -2)
    assert p["answer_MS"] == 10 * sympy.sqrt(2)
    assert abs(p["answer_angle_etm"] - 58.28) < 0.05


def test_template_is_shared_stem_compound():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.analytic_geometry import template_circle_tangent_chain

    p = _params(1)
    for detail in ("full", "short"):
        card = template_circle_tangent_chain(p, detail=detail)
        assert len(card.subparts) == 7
        assert sum(sp.marks for sp in card.subparts) == 20
        assert sum(sp.auto_marks for sp in card.subparts) == 11  # 4.4 is hand-marked
        assert not card.worked_steps
        assert all(sp.memo_steps for sp in card.subparts)
    assert problem.id in PROBLEMS
    # the stem shows C(cx; p) with the literal p, and does not draw/reveal S
    assert f";{int(p['answer_p'])})" not in card.instruction
    assert "S" not in card.instruction.replace("EC", "").replace("SEMC", "")


# --- the problem model ---------------------------------------------------------


def _ops():
    from content.steps import circle, lines

    return {**lines.OPS, **circle.OPS}


def _model(seed):
    from content.problems.circle_tangent_chain import model

    return model(_params(seed))


def test_model_answers_are_the_graded_params():
    for seed in range(60):
        p, got = _params(seed), _model(seed).answers()
        graded = {s["param_key"] for s in problem.verifier_spec}
        assert set(got) == graded
        for key in graded:
            assert got[key] == p[key], (seed, key)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in problem.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    keys = ["CEM", "tangent", "DM", "p", "S", "S_inside", "ETM"]
    assert [a.key for a in m.asks] == keys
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
    from problem_instantiation_tool.model import replay, same

    for seed in range(500):
        m = _model(seed)
        got = replay(m, _ops())
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name, got[name], value)


def test_a_slip_in_the_tangent_carries_to_dm_but_not_past_the_printed_p():
    # numbers only: the radius's own gradient taken as the tangent's. c and D
    # follow from it, so DM earns follow-through; S works from the printed p, so
    # the right S is marked correct, not followed through
    from problem_instantiation_tool.model import check

    for seed in range(40):
        p, m = _params(seed), _model(seed)
        m_me = sympy.Rational(p["dy"], p["dx"])
        c = p["ey"] - m_me * p["ex"]
        d = (-c / m_me, 0)
        typed = {
            "m_ME": m_me,
            "tangent_gradient": m_me,
            "tangent_c": c,
            "D": d,
            "answer_DM": abs(p["a"] - d[0]),
            "answer_Sx": p["answer_Sx"],
            "answer_Sy": p["answer_Sy"],
        }
        status = {v.name: v.status for v in check(m, _ops(), typed)}
        assert status["tangent_gradient"] == "wrong", seed
        # E on the y-axis: c is E's y whatever the gradient, so it's right
        assert status["tangent_c"] == ("correct" if p["ex"] == 0 else "follow_through")
        assert status["answer_DM"] == "follow_through", seed
        assert status["answer_Sx"] == status["answer_Sy"] == "correct", seed


def test_inside_or_outside_refuses_a_point_on_the_circle():
    import pytest

    from content.steps.circle import OPS, OnTheCircleError

    with pytest.raises(OnTheCircleError):
        OPS["inside_or_outside"](distance=sympy.sqrt(25), radius=5)
