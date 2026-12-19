"""
Analytical geometry — ``circle_diameter_tangent`` (the shared-stem compound, NSC
P2: one circle, a line's two points on it, the diameter, the tangent, a common
chord and a constant k).

The generator's answers are never trusted: T and V are found by walking the
circle's lattice points and keeping those on the printed line, R by reflecting
T in M, the tangent by checking it touches the circle only at R, and the common
chord by checking both crossing points (solved numerically from the two circle
equations) lie on it. Every mark is round-tripped through the verifier, and the
F1 predicate is exercised both ways.
"""

import math
import types

import sympy

from content.problems.circle_diameter_tangent import circle_diameter_tangent
from content.scope.circle_diameter_tangent import circle_diameter_tangent_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [
    "M_x",
    "M_y",
    "T_x",
    "T_y",
    "V_x",
    "V_y",
    "grad_TR",
    "R_x",
    "R_y",
    "tangent_m",
    "tangent_c",
    "chord_m",
    "chord_c",
    "k_effect",
]
_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry({circle_diameter_tangent.id: circle_diameter_tangent})
    )


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _solve(a, b, r, m, c, t_left, A, C, k_sign) -> dict:
    """Every answer from the printed givens, by brute force."""
    on_both = [
        (x, y)
        for x in range(a - r, a + r + 1)
        for y in range(b - r, b + r + 1)
        if (x - a) ** 2 + (y - b) ** 2 == r * r and y == m * x + c
    ]
    assert len(on_both) == 2, on_both
    (t, v) = sorted(on_both) if t_left else sorted(on_both, reverse=True)
    rr = (2 * a - t[0], 2 * b - t[1])
    # the tangent at R: the line through R whose only circle point is R — its
    # direction is perpendicular to MR
    du, dv = rr[0] - a, rr[1] - b
    tan_m = sympy.Rational(-du, dv)
    tan_c = rr[1] - tan_m * rr[0]
    # the common chord: the circles' crossing points, numerically
    nx, ny = (A[0] + C[0]) / 2, (A[1] + C[1]) / 2
    rho = math.dist(A, C) / 2
    d = math.dist((a, b), (nx, ny))
    along = (r * r - rho * rho + d * d) / (2 * d)
    h = math.sqrt(r * r - along * along)
    ux, uy = (nx - a) / d, (ny - b) / d
    px, py = a + along * ux, b + along * uy
    p1 = (px - h * uy, py + h * ux)
    p2 = (px + h * uy, py - h * ux)
    chord_m = (p2[1] - p1[1]) / (p2[0] - p1[0])
    chord_c = p1[1] - chord_m * p1[0]
    return {
        "M_x": a,
        "M_y": b,
        "T_x": t[0],
        "T_y": t[1],
        "V_x": v[0],
        "V_y": v[1],
        "grad_TR": sympy.Rational(rr[1] - t[1], rr[0] - t[0]),
        "R_x": rr[0],
        "R_y": rr[1],
        "tangent_m": tan_m,
        "tangent_c": tan_c,
        "chord_m": chord_m,
        "chord_c": chord_c,
        "k_effect": "smaller" if k_sign > 0 else "larger",
    }


def _solve_params(p) -> dict:
    return _solve(
        p["a"],
        p["b"],
        p["r"],
        p["line_m"],
        p["line_c"],
        p["t_left"],
        p["A"],
        p["C"],
        p["k_sign"],
    )


def test_every_answer_matches_a_brute_force_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(circle_diameter_tangent.id, seed=seed).params
        got = _solve_params(p)
        for key in _KEYS:
            if key in ("chord_m", "chord_c"):
                assert math.isclose(float(p[key]), got[key], abs_tol=1e-6), (seed, key)
            else:
                assert p[key] == got[key], (seed, key)


def test_the_tangent_touches_the_circle_only_at_r():
    eng = _eng()
    x = sympy.Symbol("x")
    for seed in range(40):
        p = eng.instantiate(circle_diameter_tangent.id, seed=seed).params
        on = sympy.solve(
            (x - p["a"]) ** 2
            + (p["tangent_m"] * x + p["tangent_c"] - p["b"]) ** 2
            - p["r"] ** 2,
            x,
        )
        assert on == [p["R_x"]], seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q4: (x − 2)² + (y − 4)² = 25, y = 2x + 5, T(−2; 1), V(2; 9),
    # m_TR = 3/4, SR: y = −4/3 x + 15; A(−3; −1), C(2; 3): 5x + 6y − 4 = 0
    # (numbers only)
    got = _solve(2, 4, 5, 2, 5, True, (-3, -1), (2, 3), 1)
    assert (got["T_x"], got["T_y"], got["V_x"], got["V_y"]) == (-2, 1, 2, 9)
    assert got["grad_TR"] == sympy.Rational(3, 4)
    assert (got["tangent_m"], got["tangent_c"]) == (sympy.Rational(-4, 3), 15)
    assert math.isclose(got["chord_m"], -5 / 6) and math.isclose(got["chord_c"], 2 / 3)
    assert got["k_effect"] == "smaller"
    from content.problems.circle_diameter_tangent import _chord

    assert _chord(2, 4, 5, (-3, -1), (2, 3)) == (
        sympy.Rational(-5, 6),
        sympy.Rational(2, 3),
    )


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(circle_diameter_tangent.id, seed=s).params for s in _SEEDS]
    assert len({(p["a"], p["b"], p["r"]) for p in ps}) > 120
    assert len({p["line_m"] for p in ps}) >= 6
    assert {p["k_effect"] for p in ps} == {"smaller", "larger"}
    assert {p["t_left"] for p in ps} == {True, False}
    assert len({(p["chord_m"], p["chord_c"]) for p in ps}) > 190


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(circle_diameter_tangent.id, seed=seed))
        assert r.marks_awarded == 14 == r.marks_possible, seed
    inst = eng.instantiate(circle_diameter_tangent.id, seed=3)
    p = inst.params
    # T and V swapped: both points lose
    swapped = {"T_x": p["V_x"], "T_y": p["V_y"], "V_x": p["T_x"], "V_y": p["T_y"]}
    assert _rate(inst, swapped).marks_awarded == 10
    # the tangent's gradient left as TR's: that mark goes, c is still marked alone
    assert _rate(inst, {"tangent_m": p["grad_TR"]}).marks_awarded == 13
    flipped = "larger" if p["k_effect"] == "smaller" else "smaller"
    assert _rate(inst, {"k_effect": flipped}).marks_awarded == 13
    assert _rate(inst, {"k_effect": p["k_effect"].upper()}).marks_awarded == 14


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(circle_diameter_tangent.id, seed=seed)
        assert circle_diameter_tangent_in_scope(inst) == [], seed


def _source(**changes):
    p = {
        "a": 2,
        "b": 4,
        "r": 5,
        "line_m": 2,
        "line_c": 5,
        "t_left": True,
        "A": (-3, -1),
        "C": (2, 3),
        "k_sign": 1,
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_construction():
    assert circle_diameter_tangent_in_scope(_source()) == []


def test_predicate_rejects_a_line_missing_lattice_points():
    (why,) = circle_diameter_tangent_in_scope(_source(line_c=6))
    assert "two whole x" in why


def test_predicate_rejects_a_line_through_the_centre():
    # a whole-number gradient through M never reaches a lattice point at a
    # whole-number radius, so the check is shown on (x − 2)² + (y − 4)² = 20,
    # where y = 2x meets it at x = 0 and x = 4
    reasons = circle_diameter_tangent_in_scope(_source(line_c=0, r=sympy.sqrt(20)))
    assert any("through M" in why for why in reasons)


def test_predicate_rejects_t_level_with_m():
    # y = x + 7 cuts the circle at T(−3; 4), level with M, and V(2; 9)
    reasons = circle_diameter_tangent_in_scope(_source(line_m=1, line_c=7))
    assert any("level with M" in why for why in reasons)


def test_predicate_rejects_circles_that_do_not_cross():
    reasons = circle_diameter_tangent_in_scope(_source(A=(20, 20), C=(21, 21)))
    assert any("does not cut" in why for why in reasons)


def test_predicate_rejects_a_vertical_chord():
    reasons = circle_diameter_tangent_in_scope(_source(A=(-3, 4), C=(1, 4)))
    assert any("vertical" in why for why in reasons)


# --- template + registration ------------------------------------------------


def test_template_builds_seven_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.analytic_geometry import template_circle_diameter_tangent

    p = _eng().instantiate(circle_diameter_tangent.id, seed=2).params
    for detail in ("full", "short"):
        card = template_circle_diameter_tangent(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [2, 4, 2, 2, 5, 6, 1]
        assert [sp.auto_marks for sp in card.subparts] == [2, 2, 2, 1, 4, 2, 1]
        assert all(sp.memo_steps for sp in card.subparts)
        assert card.graph_svg
    assert (
        PROBLEMS[circle_diameter_tangent.id].template
        is template_circle_diameter_tangent
    )


def test_the_paper_slot_takes_the_whole_question():
    from worksheets.paper import PAPERS, build_paper, question_of

    rendered = build_paper(PAPERS["2026_mj_p2"], seed=4)
    rows = [rs for rs in rendered if question_of(rs.slot.number) == "4"]
    assert [rs.slot.number for rs in rows] == [
        "4",
        "4.1",
        "4.2",
        "4.3",
        "4.4",
        "4.5",
        "4.6",
        "4.7",
    ]
    assert sum(rs.slot.marks for rs in rows) == 22
    assert not any(rs.warnings or rs.mark_warning for rs in rows)


# --- the problem model ---------------------------------------------------------


def _ops():
    from content.steps import circle, lines

    return {**lines.OPS, **circle.OPS}


def _model(seed):
    from content.problems.circle_diameter_tangent import model

    return model(_eng().instantiate(circle_diameter_tangent.id, seed=seed).params)


def test_model_answers_match_the_brute_force_solve():
    # numbers only: every graded answer the model holds, against _solve from the
    # printed givens
    for seed in range(60):
        p = _eng().instantiate(circle_diameter_tangent.id, seed=seed).params
        got, want = _model(seed).answers(), _solve_params(p)
        assert set(got) == set(_KEYS)
        for key in _KEYS:
            if key in ("chord_m", "chord_c"):  # _solve takes the chord in floats
                close = math.isclose(float(got[key]), want[key], abs_tol=1e-6)
                assert close, (seed, key)
            else:
                assert got[key] == want[key], (seed, key)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in circle_diameter_tangent.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == list(by_part)
    for a in m.asks:
        assert list(a.answers) == by_part[a.key], a.key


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

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, _ops())
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name, got[name], value)


def test_t_and_v_swapped_is_followed_through_to_the_tangent():
    # numbers only: T taken as the other crossing (the side misread). V is then
    # the root left over, and TR, R and the tangent are worked honestly from the
    # wrong T, so they earn follow-through, not a second penalty
    import sympy

    from problem_instantiation_tool.model import check

    for seed in range(30):
        p = _eng().instantiate(circle_diameter_tangent.id, seed=seed).params
        a, b = p["a"], p["b"]
        t, v = (p["V_x"], p["V_y"]), (p["T_x"], p["T_y"])  # swapped
        if t[0] == a:
            continue  # the wrong T sits straight above M: TR is vertical
        grad = sympy.Rational(t[1] - b, t[0] - a)
        if grad == 0:
            continue  # TR horizontal: the tangent is vertical, no y = mx + c
        r = (2 * a - t[0], 2 * b - t[1])
        m_sr = -1 / grad
        typed = {
            "T_x": t[0],
            "T_y": t[1],
            "V_x": v[0],
            "V_y": v[1],
            "grad_TR": grad,
            "R_x": r[0],
            "R_y": r[1],
            "tangent_m": m_sr,
            "tangent_c": r[1] - m_sr * r[0],
        }
        status = {v.name: v.status for v in check(_model(seed), _ops(), typed)}
        assert status["T_x"] == "wrong", seed
        assert status["T_y"] == "follow_through", seed  # y from the wrong x, honestly
        assert status["V_x"] == status["V_y"] == "follow_through", seed
        for key in ("grad_TR", "R_x", "R_y", "tangent_m", "tangent_c"):
            if status[key] != "correct":  # a coordinate can coincide
                assert status[key] == "follow_through", (seed, key)


def test_a_line_or_circle_that_does_not_cross_twice_raises():
    import pytest

    from content.steps.circle import NotTwoPointsError

    x, y = sympy.symbols("x y")
    circle = x**2 + y**2 - 25
    ops = _ops()
    with pytest.raises(NotTwoPointsError):
        ops["meets_line"](circle=circle, m=0, c=5)  # touches at (0; 5)
    with pytest.raises(NotTwoPointsError):
        ops["meets_line"](circle=circle, m=1, c=20)  # misses
    with pytest.raises(NotTwoPointsError):
        # AC symmetric about the x-axis, centre on it: the chord is vertical
        ops["common_chord"](circle=circle, a=(3, -4), c=(3, 4))
