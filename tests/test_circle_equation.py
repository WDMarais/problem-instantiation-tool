"""
Analytic geometry, archetype 4 — ``circle_equation``.

The oracle avoids re-using the centre = −D/2 formula. Instead it treats the
general-form equation as a black box and checks two independent facts:
  - the point (centre_x + radius, centre_y) — one radius east of the claimed
    centre — actually lies on the given circle (satisfies the equation); and
  - expanding (x − cx)² + (y − cy)² − r² reproduces the given polynomial.
Together these pin down that the claimed centre and radius describe exactly the
circle the equation defines. Distribution tests confirm both perfect-square and
irrational radii are produced (no cosmetic clamping to whole radii).
"""

import sympy

from content.problems.circle_equation import circle_equation
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_x, _y = sympy.symbols("x y")


def _eng():
    return Engine(registry=InMemoryRegistry({circle_equation.id: circle_equation}))


def _rate(inst, *answers):
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


# --- generator correctness (independent oracle) -----------------------------


def test_point_one_radius_from_centre_lies_on_the_circle():
    eng = _eng()
    for seed in range(80):
        p = eng.instantiate(circle_equation.id, seed=seed).params
        east = p["equation_poly"].subs(
            {_x: p["centre_x"] + p["radius"], _y: p["centre_y"]}
        )
        north = p["equation_poly"].subs(
            {_x: p["centre_x"], _y: p["centre_y"] + p["radius"]}
        )
        assert sympy.simplify(east) == 0, seed
        assert sympy.simplify(north) == 0, seed


def test_completed_square_reproduces_the_equation():
    eng = _eng()
    for seed in range(80):
        p = eng.instantiate(circle_equation.id, seed=seed).params
        rebuilt = (
            (_x - p["centre_x"]) ** 2 + (_y - p["centre_y"]) ** 2 - p["radius"] ** 2
        )
        assert sympy.expand(rebuilt - p["equation_poly"]) == 0, seed


def test_radius_squared_matches_the_radius():
    eng = _eng()
    for seed in range(80):
        p = eng.instantiate(circle_equation.id, seed=seed).params
        assert sympy.simplify(p["radius"] ** 2 - p["radius_sq"]) == 0, seed
        assert p["radius_sq"] > 0, seed


def test_general_form_coefficients_are_integers():
    eng = _eng()
    for seed in range(80):
        p = eng.instantiate(circle_equation.id, seed=seed).params
        assert all(isinstance(p[k], int) for k in ("D", "E", "F")), seed


def test_distribution_has_both_rational_and_irrational_radii():
    eng = _eng()
    saw_int = saw_surd = False
    for seed in range(120):
        p = eng.instantiate(circle_equation.id, seed=seed).params
        if p["radius"].is_Integer:
            saw_int = True
        else:
            saw_surd = True
    assert saw_int and saw_surd


# --- verifier round-trips ---------------------------------------------------


def test_full_marks_on_centre_and_radius():
    inst = _eng().instantiate(circle_equation.id, seed=1)
    p = inst.params
    r = _rate(inst, p["centre_x"], p["centre_y"], p["radius"])
    assert r.is_correct and r.marks_awarded == 3


def test_unsimplified_radius_is_accepted():
    # a seed whose radius simplifies (e.g. 2*sqrt(7)) — sqrt(radius_sq) must score
    eng = _eng()
    seed = next(
        s
        for s in range(200)
        if not eng.instantiate(circle_equation.id, seed=s).params["radius"].is_Integer
    )
    inst = eng.instantiate(circle_equation.id, seed=seed)
    p = inst.params
    r = _rate(inst, p["centre_x"], p["centre_y"], sympy.sqrt(p["radius_sq"]))
    assert r.is_correct and r.marks_awarded == 3


def test_centre_sign_slip_loses_centre_marks_only():
    # a seed with a non-zero, asymmetric centre so both signs actually flip
    eng = _eng()
    seed = next(
        s
        for s in range(200)
        if (pp := eng.instantiate(circle_equation.id, seed=s).params)["centre_x"]
        not in (0, pp["centre_y"])
        and pp["centre_y"] != 0
    )
    inst = eng.instantiate(circle_equation.id, seed=seed)
    p = inst.params
    r = _rate(inst, -p["centre_x"], -p["centre_y"], p["radius"])
    assert r.marks_awarded == 1 and not r.is_correct  # only the radius mark survives


def test_all_wrong_scores_zero():
    inst = _eng().instantiate(circle_equation.id, seed=1)
    p = inst.params
    r = _rate(inst, p["centre_x"] + 3, p["centre_y"] + 3, p["radius"] + 1)
    assert r.marks_awarded == 0


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.circle_equation import model

    return model(_eng().instantiate(circle_equation.id, seed=seed).params)


def test_model_answers_rebuild_the_given_equation():
    # numbers only: the centre and radius the model answers, written back out as
    # a circle, expand to the equation it was given
    for seed in range(80):
        m = _model(seed)
        got = m.answers()
        assert set(got) == {"centre_x", "centre_y", "radius"}
        back = (_x - got["centre_x"]) ** 2 + (_y - got["centre_y"]) ** 2
        back -= got["radius"] ** 2
        assert sympy.expand(back - m.givens["equation"]) == 0, seed


def test_the_one_ask_answers_the_graded_keys():
    assert [(a.key, a.answers) for a in _model(1).asks] == [
        ("centre_radius", ("centre_x", "centre_y", "radius"))
    ]
    keys = tuple(s["param_key"] for s in circle_equation.verifier_spec)
    assert keys == _model(1).ask("centre_radius").answers


def test_replaying_the_ops_gives_every_stored_result():
    from content.steps import circle
    from problem_instantiation_tool.model import replay, same

    for seed in range(400):
        m = _model(seed)
        got = replay(m, circle.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name, got[name], value)


def test_a_centre_sign_slip_leaves_the_radius_correct():
    # numbers only: the centre read as (D/2; E/2) instead of (−D/2; −E/2); r² and
    # r don't depend on that sign, so they stay right
    from content.steps import circle
    from problem_instantiation_tool.model import check

    for seed in range(40):
        p = _eng().instantiate(circle_equation.id, seed=seed).params
        if p["centre_x"] == 0 or p["centre_y"] == 0:
            continue  # the slip changes nothing on that axis
        typed = {
            "centre_x": -p["centre_x"],
            "centre_y": -p["centre_y"],
            "radius_sq": p["radius_sq"],
            "radius": p["radius"],
        }
        status = {v.name: v.status for v in check(_model(seed), circle.OPS, typed)}
        assert status == {
            "centre_x": "wrong",
            "centre_y": "wrong",
            "radius_sq": "correct",
            "radius": "correct",
        }, seed


def test_complete_square_refuses_what_is_not_a_circle():
    import pytest

    from content.steps.circle import OPS, NotACircleError

    for bad in (
        2 * _x**2 + _y**2 - 4,  # x² and y² coefficients differ
        _x**2 + _y**2 + _x * _y - 4,  # an xy term
        _x**2 + _y**2 + 4,  # radius² negative
    ):
        with pytest.raises(NotACircleError):
            OPS["complete_square"](equation=bad)
