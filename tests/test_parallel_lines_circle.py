"""
Analytical geometry — ``parallel_lines_circle`` (the shared-stem compound, NSC
P2: AS through C with B the midpoint of AC, LF parallel to it through F, AE
meeting LF at E, the circle through C, S and F, and the angle AEG).

The generator's answers are never trusted: A, LF, E and the circle are solved
again from the printed givens with SymPy, and the angle is measured at E from
the points themselves. Every mark is round-tripped through the verifier, and the
F1 predicate is exercised both ways.
"""

import math
import types

import sympy

from content.problems.parallel_lines_circle import parallel_lines_circle
from content.scope.parallel_lines_circle import parallel_lines_circle_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [
    "A_x",
    "A_y",
    "lf_m",
    "lf_c",
    "E_x",
    "E_y",
    "circle_k",
    "r_sq",
    "theta_ae",
    "theta_lf",
    "angle_AEG",
]
_SEEDS = range(200)
x, y = sympy.symbols("x y")


def _eng():
    return Engine(
        registry=InMemoryRegistry({parallel_lines_circle.id: parallel_lines_circle})
    )


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    ).marks_awarded


def _solve(c, f, B, ae_m, ae_c, S):
    """Everything the parts ask, from the givens alone."""
    A = (2 * B[0], 2 * B[1] - c)
    m = sympy.Rational(B[1] - c, B[0])
    sol = sympy.solve([y - (ae_m * x + ae_c), y - (m * x + f)], [x, y], dict=True)
    (e,) = sol
    E = (e[x], e[y])
    # the circle through C, S, F: x² + y² + Dx + Ey + F' = 0
    D, Ey, Fc = sympy.symbols("D Ey Fc")
    eqs = [px**2 + py**2 + D * px + Ey * py + Fc for px, py in ((0, c), S, (0, f))]
    (circ,) = sympy.solve(eqs, [D, Ey, Fc], dict=True)
    centre = (-circ[D] / 2, -circ[Ey] / 2)
    r_sq = centre[0] ** 2 + centre[1] ** 2 - circ[Fc]
    g = (-sympy.Rational(f) / m, 0)
    ea = (float(A[0] - E[0]), float(A[1] - E[1]))
    eg = (float(g[0] - E[0]), float(g[1] - E[1]))
    angle = math.degrees(
        math.acos((ea[0] * eg[0] + ea[1] * eg[1]) / (math.hypot(*ea) * math.hypot(*eg)))
    )
    return A, m, E, centre, r_sq, angle


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(parallel_lines_circle.id, seed=seed).params
        A, m, E, centre, r_sq, angle = _solve(
            p["c"], p["f"], p["B"], p["ae_m"], p["ae_c"], p["S"]
        )
        assert (p["A_x"], p["A_y"]) == A, seed
        assert (p["lf_m"], p["lf_c"]) == (m, p["f"]), seed
        assert (p["E_x"], p["E_y"]) == E, seed
        assert (0, p["circle_k"]) == centre and p["r_sq"] == r_sq, seed
        assert abs(p["angle_AEG"] - angle) < 0.02, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q3: C(0; 6), B(−4; 8), F(0; −6), AE y = −7/2·x − 18,
    # S(24/5; 18/5): A(−8; 10), LF y = −x/2 − 6, E(−4; −4), x² + y² = 36,
    # ∠AEG = 47.49° (numbers only)
    S = (sympy.Rational(24, 5), sympy.Rational(18, 5))
    A, m, E, centre, r_sq, angle = _solve(6, -6, (-4, 8), sympy.Rational(-7, 2), -18, S)
    assert A == (-8, 10) and m == sympy.Rational(-1, 2) and E == (-4, -4)
    assert centre == (0, 0) and r_sq == 36
    assert round(angle, 2) == 47.49


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(parallel_lines_circle.id, seed=s).params for s in _SEEDS]
    assert {p["A_x"] > 0 for p in ps} == {True, False}  # both mirror images
    assert {p["ae_m"] > 0 for p in ps} == {True, False}
    assert any(not p["ae_m"].is_integer for p in ps)
    assert any(not p["circle_k"].is_integer for p in ps)
    assert any(p["circle_k"] == 0 for p in ps)
    assert len({p["angle_AEG"] for p in ps}) > 100
    assert max(p["angle_AEG"] for p in ps) > 90


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        assert _rate(eng.instantiate(parallel_lines_circle.id, seed=seed)) == 11
    inst = eng.instantiate(parallel_lines_circle.id, seed=3)
    p = inst.params
    assert _rate(inst, {"A_x": p["A_x"] + 1}) == 10
    # the gradient's reciprocal, the classic slip, loses that mark only
    assert _rate(inst, {"lf_m": 1 / p["lf_m"]}) == 10
    assert _rate(inst, {"r_sq": sympy.sqrt(p["r_sq"])}) == 10
    assert _rate(inst, {"angle_AEG": p["angle_AEG"] + 0.04}) == 11
    assert _rate(inst, {"angle_AEG": 180 - p["angle_AEG"]}) == 10


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(parallel_lines_circle.id, seed=seed)
        assert parallel_lines_circle_in_scope(inst) == [], seed


def _source(**changes):
    p = {
        "c": 6,
        "f": -6,
        "B": (-4, 8),
        "ae_m": sympy.Rational(-7, 2),
        "ae_c": -18,
        "S": (sympy.Rational(24, 5), sympy.Rational(18, 5)),
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_figure():
    assert parallel_lines_circle_in_scope(_source()) == []


def test_predicate_rejects_a_line_ae_that_misses_a():
    reasons = parallel_lines_circle_in_scope(_source(ae_c=-17))
    assert any("not on AE" in why for why in reasons)


def test_predicate_rejects_an_s_not_at_the_right_angle():
    (why,) = parallel_lines_circle_in_scope(_source(S=(2, 5)))
    assert "perpendicular" in why


def test_predicate_rejects_f_above_the_axis():
    reasons = parallel_lines_circle_in_scope(_source(f=1))
    assert any("either side" in why for why in reasons)


# --- template + registration ------------------------------------------------


def test_template_builds_five_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.analytic_geometry import template_parallel_lines_circle

    for seed in range(20):
        p = _eng().instantiate(parallel_lines_circle.id, seed=seed).params
        for detail in ("full", "short"):
            card = template_parallel_lines_circle(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [3, 3, 3, 5, 4]
            assert [sp.auto_marks for sp in card.subparts] == [2, 2, 2, 2, 3]
            assert card.graph_svg.startswith("<svg")
            memo = card.subparts[4].memo_steps
            shown = memo[-1].rsplit("= ", 1)[1].removesuffix(r"^\circ")
            assert "." not in shown  # an NSC memo prints 34{,}38
            assert float(shown.replace("{,}", ".")) == p["angle_AEG"]
            # S's fractions are typeset, never printed as 17/13
            assert "/" not in " ".join(card.subparts[3].memo_steps)
    assert PROBLEMS[parallel_lines_circle.id].template is template_parallel_lines_circle


def test_the_paper_slot_takes_the_whole_question():
    from worksheets.paper import PAPERS, build_paper, question_of

    rendered = build_paper(PAPERS["2026_mj_p2"], seed=4)
    rows = [rs for rs in rendered if question_of(rs.slot.number) == "3"]
    assert [rs.slot.number for rs in rows] == ["3", "3.1", "3.2", "3.3", "3.4", "3.5"]
    assert sum(rs.slot.marks for rs in rows) == 18
    assert not any(rs.warnings or rs.mark_warning for rs in rows)
