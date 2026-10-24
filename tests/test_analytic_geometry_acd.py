"""
Analytical geometry — ``analytic_geometry_acd`` (P2 Q3, another year's shape).

Every stored answer is checked against an independent oracle rebuilt from the
drawn integers with ``fractions`` and ``math``: DC through two points, k from
collinearity, the lengths by ``math.hypot``, E as the intersection of the
parallel through B with AD (solved here by Cramer's rule, never read off the
generator's own E), the areas by the shoelace formula, and A as the point on
AC's line at the given distance from C on the stated side. None of it reuses the
generator's derived keys.
"""

from __future__ import annotations

import math
import random
from collections import Counter
from fractions import Fraction

import pytest
import sympy

from content.problems.analytic_geometry_acd import (
    _DIRECTIONS,
    _MAX_STEP,
    _SPLITS,
    _gen,
    _instance,
    problem,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep


def _params(seed):
    return _gen(random.Random(seed))


def _F(x) -> Fraction:
    """A sympy Rational/Integer as a Fraction, through its string form."""
    return Fraction(str(x))


def _meet(p0, d0, p1, d1):
    """Where p0 + s·d0 meets p1 + r·d1 (Cramer's rule), exactly."""
    det = d1[0] * d0[1] - d0[0] * d1[1]
    assert det != 0
    rx, ry = p1[0] - p0[0], p1[1] - p0[1]
    s = Fraction(d1[0] * ry - rx * d1[1], 1) / det
    return (p0[0] + s * d0[0], p0[1] + s * d0[1])


def _shoelace(*pts) -> Fraction:
    acc = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return abs(Fraction(acc)) / 2


def _points(p) -> dict:
    """A, C, D, B (with the stored k) as exact Fraction pairs."""
    return {
        "A": (_F(p["answer_Ax"]), _F(p["answer_Ay"])),
        "C": (Fraction(p["c_x"]), Fraction(0)),
        "D": (Fraction(p["d_x"]), Fraction(p["d_y"])),
        "B": (Fraction(p["b_x"]), _F(p["answer_k"])),
    }


# --- the oracle: two-point form, collinearity, hypot -------------------------


def test_dc_line_matches_the_two_point_form():
    for seed in range(200):
        p = _params(seed)
        pts = _points(p)
        (cx, cy), (dx, dy) = pts["C"], pts["D"]
        m = (dy - cy) / (dx - cx)
        assert _F(p["answer_grad_DC"]) == m, seed
        assert _F(p["answer_c_DC"]) == cy - m * cx, seed


def test_k_puts_b_on_dc_strictly_between_d_and_c():
    for seed in range(200):
        p = _params(seed)
        pts = _points(p)
        (cx, cy), (dx, dy), (bx, k) = pts["C"], pts["D"], pts["B"]
        assert (bx - cx) * (dy - cy) == (k - cy) * (dx - cx), seed  # collinear
        assert min(cx, dx) < bx < max(cx, dx), seed
        assert k == int(k), seed  # B is a lattice point, so k is an integer


def test_lengths_and_their_ratio_match_hypot():
    for seed in range(200):
        p = _params(seed)
        pts = _points(p)
        (cx, cy), (dx, dy), (bx, k) = pts["C"], pts["D"], pts["B"]
        dc = math.hypot(float(dx - cx), float(dy - cy))
        db = math.hypot(float(dx - bx), float(dy - k))
        assert abs(float(p["answer_DC"]) - dc) < 1e-9, seed
        assert abs(float(p["answer_DB_DC"]) - db / dc) < 1e-12, seed
        assert 0 < float(p["answer_DB_DC"]) < 1, seed


# --- the oracle: E by intersection, the areas by shoelace --------------------


def _e_point(p):
    """E: the parallel to CA through B, met with AD — solved independently."""
    pts = _points(p)
    A, C, D, B = pts["A"], pts["C"], pts["D"], pts["B"]
    ca = (A[0] - C[0], A[1] - C[1])
    ad = (D[0] - A[0], D[1] - A[1])
    return _meet(B, ca, A, ad)


def test_e_lies_on_ad_where_the_parallel_through_b_cuts_it():
    for seed in range(200):
        p = _params(seed)
        ex, ey = _e_point(p)
        assert (ex, ey) == (_F(p["e_x"]), _F(p["e_y"])), seed
        A, D = _points(p)["A"], _points(p)["D"]
        # E = A + s·(D − A) with 0 < s < 1: strictly inside AD (AD may be vertical)
        ad = (D[0] - A[0], D[1] - A[1])
        s = ((ex - A[0]) * ad[0] + (ey - A[1]) * ad[1]) / (ad[0] ** 2 + ad[1] ** 2)
        assert 0 < s < 1, seed


def test_area_ratio_matches_the_shoelace_areas():
    for seed in range(300):
        p = _params(seed)
        pts = _points(p)
        A, C, D, B = pts["A"], pts["C"], pts["D"], pts["B"]
        E = _e_point(p)
        dbe = _shoelace(D, B, E)
        dca = _shoelace(D, C, A)
        want = dbe / dca if p["area_ask"] == "triangle" else dbe / _shoelace(B, C, A, E)
        assert _F(p["answer_area_ratio"]) == want, seed
        assert dbe < dca, seed  # the cut-off triangle is the smaller one


# --- the oracle: A on its line, at its distance, on its side -----------------


def test_a_is_on_ac_at_the_given_length_on_the_stated_side():
    for seed in range(300):
        p = _params(seed)
        c, m = p["c_x"], float(p["grad_ac"])
        step = math.sqrt(p["ac2"] / (1 + m * m))  # |x_A − c| from AC² = (1+m²)(x−c)²
        ax, ay = float(p["answer_Ax"]), float(p["answer_Ay"])
        assert min(abs(ax - (c + step)), abs(ax - (c - step))) < 1e-9, seed
        assert abs(ay - m * (ax - c)) < 1e-9, seed
        assert abs(math.hypot(ax - c, ay) - math.sqrt(p["ac2"])) < 1e-9, seed
        assert (ay > 0) == (p["side"] == "above"), seed
        assert p["grad_ac"] != p["answer_grad_DC"], seed  # a triangle, not a line


def test_the_triangle_is_never_flat():
    # law of cosines on the three side lengths: a near-collinear A, C, D would draw
    # as a single line
    for seed in range(300):
        p = _params(seed)
        A = (float(p["answer_Ax"]), float(p["answer_Ay"]))
        C, D = (float(p["c_x"]), 0.0), (float(p["d_x"]), float(p["d_y"]))
        a, c, d = math.dist(C, D), math.dist(A, D), math.dist(A, C)  # opposite A, C, D
        angles = [
            math.degrees(math.acos((y * y + z * z - x * x) / (2 * y * z)))
            for x, y, z in ((a, c, d), (c, a, d), (d, a, c))
        ]
        assert abs(sum(angles) - 180) < 1e-6, seed
        assert min(angles) >= 20 - 1e-9, (seed, angles)


def test_the_rejected_point_is_the_other_root_on_the_other_side():
    for seed in range(200):
        p = _params(seed)
        c = p["c_x"]
        assert p["rejected_x"] - c == -(int(p["answer_Ax"]) - c), seed
        assert p["rejected_y"] == -int(p["answer_Ay"]), seed
        # so the stated side, not arithmetic, is what rejects it
        assert (p["rejected_y"] > 0) != (p["side"] == "above"), seed


# --- distribution honesty ----------------------------------------------------


def test_the_split_ratio_is_not_stuck_on_a_half():
    ratios = Counter(_params(seed)["answer_DB_DC"] for seed in range(600))
    assert len(ratios) == 9, ratios  # every (g; j) with j coprime to g, g ≤ 5
    assert max(ratios.values()) < 0.2 * 600, ratios.most_common(3)


def test_dc_gradient_is_not_crowded_by_the_long_splits():
    # a long DC only fits a short direction; the step bound keeps that from
    # piling DC's gradient onto a few small values
    grads = Counter(_params(seed)["answer_grad_DC"] for seed in range(1000))
    assert len(grads) > 30, grads
    assert max(grads.values()) < 0.1 * 1000, grads.most_common(3)


def test_sides_asks_and_gradients_all_vary():
    ps = [_params(seed) for seed in range(300)]
    assert {p["side"] for p in ps} == {"above", "below"}
    assert {p["area_ask"] for p in ps} == {"triangle", "quad"}
    assert len({p["answer_grad_DC"] for p in ps}) > 20
    assert len({p["answer_area_ratio"] for p in ps}) > 15
    # DC is a surd on most seeds but a whole number on some
    assert 0 < sum(p["answer_DC"].is_integer for p in ps) < len(ps)


def test_the_source_numbers_are_reachable():
    # NSC 2024 Nov P2 Q3: DC has gradient -3/4 and length 15, and k = -6
    assert (3, 2) in _SPLITS and (4, -3) in _DIRECTIONS and 3 * 4 <= _MAX_STEP
    p = _instance(c=2, u=4, v=-3, g=3, j=2, p=1, q=2, t=1, area_ask="triangle")
    assert p["answer_grad_DC"] == Fraction(-3, 4)
    assert p["answer_DC"] == 15
    assert p["answer_k"] == -6
    assert p["answer_DB_DC"] == Fraction(1, 3)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"j": 3},  # B not strictly inside DC
        {"p": 4, "q": -3},  # AC parallel to DC
        {"area_ask": "circle"},  # not an area comparison this card makes
    ],
)
def test_an_impossible_figure_is_loud(kwargs):
    args = dict(c=2, u=4, v=-3, g=3, j=2, p=1, q=2, t=1, area_ask="triangle")
    with pytest.raises(ValueError):
        _instance(**{**args, **kwargs})


# --- verifier round-trips ----------------------------------------------------


_KEYS = [s["param_key"] for s in problem.verifier_spec]


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def _engine():
    return Engine(registry=InMemoryRegistry({problem.id: problem}))


def test_verifier_grades_all_eight():
    eng = _engine()
    for seed in range(40):
        inst = eng.instantiate(problem.id, seed=seed)
        res = _rate(inst, *(inst.params[k] for k in _KEYS))
        assert res.marks_awarded == 8 and res.is_correct, seed


def test_a_wrong_area_ratio_loses_only_its_mark():
    eng = _engine()
    for seed in range(20):
        inst = eng.instantiate(problem.id, seed=seed)
        answers = [inst.params[k] for k in _KEYS]
        answers[5] = inst.params["answer_DB_DC"]  # the ratio, not its square
        res = _rate(inst, *answers)
        assert res.marks_awarded == 7 and not res.is_correct, seed


def test_keeping_the_rejected_point_loses_both_of_as_marks():
    eng = _engine()
    for seed in range(20):
        inst = eng.instantiate(problem.id, seed=seed)
        p = inst.params
        answers = [p[k] for k in _KEYS]
        answers[6], answers[7] = p["rejected_x"], p["rejected_y"]
        res = _rate(inst, *answers)
        assert res.marks_awarded == 6 and not res.is_correct, seed


# --- the compound template ----------------------------------------------------


def test_template_is_shared_stem_compound():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.analytic_geometry import template_analytic_geometry_acd

    p = _params(1)
    for detail in ("full", "short"):
        card = template_analytic_geometry_acd(p, detail=detail)
        # gradient, equation, k, length, DB/DC, the area ratio, A
        assert len(card.subparts) == 7
        assert sum(sp.marks for sp in card.subparts) == 19
        assert sum(sp.auto_marks for sp in card.subparts) == 8
        assert not card.worked_steps  # a compound stem carries no worked steps
        assert all(sp.memo_steps for sp in card.subparts)
        assert card.graph_svg
    assert problem.id in PROBLEMS


def test_the_stem_gives_away_neither_k_nor_a():
    from worksheets.templates.analytic_geometry import template_analytic_geometry_acd

    for seed in range(40):
        p = _params(seed)
        stem = template_analytic_geometry_acd(p).instruction
        assert f"{p['b_x']};{p['answer_k']}" not in stem, seed
        assert f"({p['answer_Ax']};{p['answer_Ay']})" not in stem, seed


def test_the_length_part_asks_for_surd_form_only_when_dc_is_one():
    from worksheets.templates.analytic_geometry import template_analytic_geometry_acd

    seen = set()
    for seed in range(200):
        p = _params(seed)
        part = next(
            sp for sp in template_analytic_geometry_acd(p).subparts if sp.part == "DC"
        )
        surd = not p["answer_DC"].is_integer
        assert ("surd form" in part.instruction) == surd, seed
        seen.add(surd)
    assert seen == {True, False}


def test_the_area_part_names_the_parallel_and_ends_on_the_ratio():
    from worksheets.templates.analytic_geometry import template_analytic_geometry_acd

    for seed in range(40):
        p = _params(seed)
        part = next(
            sp
            for sp in template_analytic_geometry_acd(p).subparts
            if sp.part == "area_ratio"
        )
        assert r"BE \parallel CA" in part.instruction, seed
        assert (r"BCAE" in part.instruction) == (p["area_ask"] == "quad"), seed
        want = sympy.latex(p["answer_area_ratio"])
        assert part.memo_steps[-1].endswith(f"= {want}"), seed
