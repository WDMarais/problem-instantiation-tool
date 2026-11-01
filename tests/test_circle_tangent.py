"""
Analytic geometry, archetype 5 — ``circle_tangent``.

The strong oracle is a genuine tangency check, independent of the −dx/dy
construction: substitute the emitted line into the circle
(x−h)² + (y−k)² = r² and confirm the resulting quadratic in x has a *double*
root (discriminant 0) at x = px — i.e. the line touches the circle at exactly P.
Supporting checks: the tangent is perpendicular to the radius (product of
gradients −1) and passes through P. Distribution tests guard both gradient signs
and that no radius is horizontal/vertical.
"""

import sympy

from content.problems.circle_tangent import circle_tangent
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.analytic_geometry import template_circle_tangent

_x, _y = sympy.symbols("x y")


def _eng():
    return Engine(registry=InMemoryRegistry({circle_tangent.id: circle_tangent}))


def _rate(inst, *answers):
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


# --- card text --------------------------------------------------------------


def test_instruction_names_the_point_once():
    p = _eng().instantiate(circle_tangent.id, seed=1).params
    card = template_circle_tangent(p)
    assert card.instruction.startswith(rf"$P({p['px']};\ {p['py']})$ lies on")


# --- generator correctness (independent oracle) -----------------------------


def test_line_is_tangent_double_root_at_p():
    eng = _eng()
    for seed in range(80):
        p = eng.instantiate(circle_tangent.id, seed=seed).params
        circle = (_x - p["h"]) ** 2 + (_y - p["k"]) ** 2 - p["radius_sq"]
        substituted = circle.subs(_y, p["tangent_rhs"])
        quad = sympy.Poly(sympy.expand(substituted), _x)
        a, b, cc = quad.all_coeffs()
        assert sympy.simplify(b**2 - 4 * a * cc) == 0, seed  # tangency
        assert sympy.simplify(-b / (2 * a) - p["px"]) == 0, seed  # touches at P


def test_tangent_perpendicular_to_radius():
    eng = _eng()
    for seed in range(80):
        p = eng.instantiate(circle_tangent.id, seed=seed).params
        assert p["tangent_gradient"] * p["radius_gradient"] == -1, seed


def test_tangent_passes_through_p():
    eng = _eng()
    for seed in range(80):
        p = eng.instantiate(circle_tangent.id, seed=seed).params
        assert p["tangent_rhs"].subs(_x, p["px"]) == p["py"], seed


def test_point_lies_on_the_circle():
    eng = _eng()
    for seed in range(80):
        p = eng.instantiate(circle_tangent.id, seed=seed).params
        assert (p["px"] - p["h"]) ** 2 + (p["py"] - p["k"]) ** 2 == p["radius_sq"], seed


def test_distribution_covers_both_gradient_signs():
    eng = _eng()
    saw_pos = saw_neg = False
    for seed in range(120):
        p = eng.instantiate(circle_tangent.id, seed=seed).params
        assert p["px"] != p["h"] and p["py"] != p["k"], seed  # no degenerate radius
        saw_pos |= p["tangent_gradient"] > 0
        saw_neg |= p["tangent_gradient"] < 0
    assert saw_pos and saw_neg


# --- verifier round-trips ---------------------------------------------------


def test_full_marks_on_gradient_and_equation():
    inst = _eng().instantiate(circle_tangent.id, seed=1)
    p = inst.params
    r = _rate(inst, p["tangent_gradient"], p["tangent_rhs"])
    assert r.is_correct and r.marks_awarded == 3


def test_using_radius_gradient_scores_zero():
    inst = _eng().instantiate(circle_tangent.id, seed=1)
    p = inst.params
    wrong_rhs = p["radius_gradient"] * _x + (p["py"] - p["radius_gradient"] * p["px"])
    r = _rate(inst, p["radius_gradient"], wrong_rhs)
    assert r.marks_awarded == 0


def test_right_gradient_wrong_intercept_keeps_one():
    inst = _eng().instantiate(circle_tangent.id, seed=1)
    p = inst.params
    r = _rate(inst, p["tangent_gradient"], p["tangent_rhs"] + 3)
    assert r.marks_awarded == 1 and not r.is_correct


def test_equivalent_equation_form_is_accepted():
    inst = _eng().instantiate(circle_tangent.id, seed=2)
    p = inst.params
    rearranged = sympy.expand(p["tangent_rhs"] * 1)
    r = _rate(inst, p["tangent_gradient"], rearranged)
    assert r.is_correct and r.marks_awarded == 3


def test_all_wrong_scores_zero():
    inst = _eng().instantiate(circle_tangent.id, seed=1)
    p = inst.params
    r = _rate(inst, p["tangent_gradient"] + 2, p["tangent_rhs"] + 9)
    assert r.marks_awarded == 0


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.circle_tangent import model

    return model(_eng().instantiate(circle_tangent.id, seed=seed).params)


def test_model_answers_touch_the_circle_at_p():
    # numbers only: the line the model answers meets the circle through P with
    # centre C in a double root at P's x, and its gradient is the line's
    for seed in range(80):
        m = _model(seed)
        (h, k), (px, py) = m.givens["centre"], m.givens["point"]
        got = m.answers()
        rhs = got["tangent_rhs"]
        r2 = (px - h) ** 2 + (py - k) ** 2
        meet = sympy.Poly(sympy.expand((_x - h) ** 2 + (rhs - k) ** 2 - r2), _x)
        assert sympy.discriminant(meet) == 0, seed
        assert sympy.solve(meet, _x) == [px], seed
        assert sympy.diff(rhs, _x) == got["tangent_gradient"], seed


def test_the_one_ask_answers_the_graded_keys():
    assert [(a.key, a.answers) for a in _model(1).asks] == [
        ("tangent", ("tangent_gradient", "tangent_rhs"))
    ]
    keys = tuple(s["param_key"] for s in circle_tangent.verifier_spec)
    assert keys == _model(1).ask("tangent").answers


def test_replaying_the_ops_gives_every_stored_result():
    from content.steps import lines
    from problem_instantiation_tool.model import replay, same

    for seed in range(400):
        m = _model(seed)
        got = replay(m, lines.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name, got[name], value)


def test_the_radius_gradient_used_as_the_tangent_is_followed_through():
    # numbers only: the perpendicular step skipped, so the "tangent" has the
    # radius's gradient; c and the line are then worked from it honestly
    from content.steps import lines
    from problem_instantiation_tool.model import check

    for seed in range(40):
        m = _model(seed)
        (h, k), (px, py) = m.givens["centre"], m.givens["point"]
        m_cp = sympy.Rational(py - k, px - h)
        if m_cp == m.ask("tangent").result("tangent_gradient"):
            continue  # m = −1/m, impossible over the rationals, but say so
        c = py - m_cp * px
        typed = {
            "radius_gradient": m_cp,
            "tangent_gradient": m_cp,
            "c": c,
            "tangent_rhs": m_cp * _x + c,
        }
        status = {v.name: v.status for v in check(m, lines.OPS, typed)}
        assert status == {
            "radius_gradient": "correct",
            "tangent_gradient": "wrong",
            # P on the y-axis: c is P's y whatever the gradient, so it's right
            "c": "correct" if px == 0 else "follow_through",
            "tangent_rhs": "follow_through",
        }, seed
