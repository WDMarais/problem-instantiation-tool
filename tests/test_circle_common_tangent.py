"""
``circle_common_tangent`` (2023 November P2 Q4): a small circle about the origin,
a larger one about G(t; 0), and a tangent common to both.

The generator's answers are never trusted: ``_solve`` works every graded value out
from what the card prints (r², D's y and quadrant, E), with plain fractions and
``math.sqrt``, not through the ops. Every mark is round-tripped through the
verifier, and the F1 predicate is exercised both ways. Source numbers only.
"""

import math
import types
from fractions import Fraction

import pytest
import sympy

from content.problems.circle_common_tangent import circle_common_tangent
from content.scope.circle_common_tangent import circle_common_tangent_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [s["param_key"] for s in circle_common_tangent.verifier_spec]
_SEEDS = range(200)
_x, _y = sympy.symbols("x y")


def _eng():
    return Engine(
        registry=InMemoryRegistry({circle_common_tangent.id: circle_common_tangent})
    )


def _solve(n, dy, quadrant, ex, ey) -> dict:
    """Every graded value from the printed givens."""
    root = math.isqrt(n - dy * dy)
    p = root if quadrant in (1, 4) else -root
    fx, fy = 2 * ex - p, 2 * ey - dy
    m = Fraction(ey - dy, ex - p)
    t = fx + fy * m  # (0 − y_F)/(t − x_F) = −1/m
    big = (fx - t) ** 2 + fy**2
    gap = math.sqrt(big) - math.sqrt(n)
    return {
        "p": p,
        "F_x": fx,
        "F_y": fy,
        "tangent_m": m,
        "tangent_c": dy - m * p,
        "m_GF": -1 / m,
        "t": t,
        "large_r_sq": big,
        # x² + y² − 2t·x + t² − R², as its coefficients
        "large_circle": (-2 * t, t * t - big),
        "k_left": float(t) - gap,
        "k_right": float(t) + gap,
    }


def _solve_params(p) -> dict:
    from content.problems.circle_common_tangent import quadrant

    return _solve(
        p["small_r_sq"], p["D_y"], quadrant((p["p"], p["D_y"])), p["E_x"], p["E_y"]
    )


def _same(got, want) -> bool:
    if isinstance(want, float):
        return math.isclose(float(got), want, abs_tol=1e-9)
    if isinstance(want, tuple):  # the large circle, by its x and constant terms
        poly = sympy.Poly(sympy.expand(got), _x, _y)
        return (
            poly.coeff_monomial(_x**2) == 1
            and poly.coeff_monomial(_y**2) == 1
            and poly.coeff_monomial(_y) == 0
            and _same(poly.coeff_monomial(_x), want[0])
            and _same(poly.coeff_monomial(1), want[1])
        )
    return (
        Fraction(int(got.p), int(got.q)) == want if hasattr(got, "q") else got == want
    )


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(circle_common_tangent.id, seed=seed).params
        want = _solve_params(p)
        assert want["p"] == p["p"], seed  # the printed p is the quadrant's root
        for key in _KEYS:
            assert _same(p[key], want[key]), (seed, key, p[key], want[key])


def test_the_source_numbers_reproduce_its_answers():
    # 2023 November P2 Q4, numbers only: x² + y² = 20, D(p; −2) in the fourth
    # quadrant, E(6; 2)
    got = _solve(20, -2, 4, 6, 2)
    assert got["p"] == 4 and (got["F_x"], got["F_y"]) == (8, 6)
    assert (got["tangent_m"], got["tangent_c"], got["m_GF"]) == (
        2,
        -10,
        Fraction(-1, 2),
    )
    assert got["t"] == 20 and got["large_r_sq"] == 180
    assert got["large_circle"] == (-40, 220)
    # and the generator's own construction reaches it, with the surds exact
    params = _source()
    assert (params["k_left"], params["k_right"]) == (
        20 - 4 * sympy.sqrt(5),
        20 + 4 * sympy.sqrt(5),
    )
    assert sympy.expand(params["large_circle"]) == _x**2 + _y**2 - 40 * _x + 220


def test_draws_exercise_variety():
    from content.problems.circle_common_tangent import quadrant

    eng = _eng()
    ps = [eng.instantiate(circle_common_tangent.id, seed=s).params for s in range(600)]
    assert len({(p["p"], p["D_y"], p["i"]) for p in ps}) > 90  # of the 108
    assert {quadrant((p["p"], p["D_y"])) for p in ps} == {1, 2, 3, 4}
    assert len({p["small_r_sq"] for p in ps}) == 14
    ratios = {sympy.sqrt(sympy.Rational(p["large_r_sq"], p["small_r_sq"])) for p in ps}
    assert ratios == {
        sympy.Rational(5, 3),
        2,
        3,
        sympy.Rational(7, 2),
        4,
        sympy.Rational(13, 3),
        5,
    }
    # a square r² gives whole-number k: kept, as a well-posed coincidence
    assert any(p["k_left"].is_integer for p in ps)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(circle_common_tangent.id, seed=seed))
        assert r.marks_awarded == 10 == r.marks_possible, seed
    inst = eng.instantiate(circle_common_tangent.id, seed=2)
    p = inst.params
    # the radius's gradient given for the tangent's: that mark only
    assert _rate(inst, {"tangent_m": -1 / p["tangent_m"]}).marks_awarded == 9
    # R − r taken as R + r for one value
    wrong = p["t"] + p["r_large"] + p["r_small"]
    assert _rate(inst, {"k_right": wrong}).marks_awarded == 9
    # a calculator decimal for a surd k still earns its mark
    decimal = round(float(p["k_left"]), 4)
    assert _rate(inst, {"k_left": decimal}).marks_awarded == 10


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(circle_common_tangent.id, seed=seed)
        assert circle_common_tangent_in_scope(inst) == [], seed


def _source(**changes):
    """The source's figure as params, through the generator's own replay."""
    from collections import defaultdict

    from content.problems import circle_common_tangent as mod
    from problem_instantiation_tool.model import ProblemModel, replay

    drawn = dict(p=4, D_y=-2, i=2, small_r_sq=20, E_x=6, E_y=2)
    drawn.update(changes)
    blank = ProblemModel("x", mod._givens(drawn), mod._asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, mod.OPS)}


def _in_scope(params):
    return circle_common_tangent_in_scope(types.SimpleNamespace(params=params))


def test_predicate_accepts_the_source_figure():
    assert _in_scope(_source()) == []


def test_predicate_rejects_e_off_the_tangent():
    # numbers only: E(6; 3) makes F(8; 8), and DF is not perpendicular to OD
    reasons = _in_scope({**_source(), "E_y": 3})
    assert any("not the tangent" in r for r in reasons)


def test_predicate_rejects_g_on_os_side():
    # numbers only: E(3; −4) makes F(2; −6) and t = −10, on O's side of DF
    reasons = _in_scope({**_source(), "E_x": 3, "E_y": -4})
    assert any("between O and G" in r for r in reasons)


def test_predicate_rejects_a_large_circle_too_large_for_the_diagram():
    # numbers only: E(8; 6) makes F(12; 14), t = 40 and R² = 980 = 49 × 20
    reasons = _in_scope({**_source(), "E_x": 8, "E_y": 6})
    assert any("25r²" in r for r in reasons)


def test_template_builds_six_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.analytic_geometry import template_circle_common_tangent

    assert PROBLEMS[circle_common_tangent.id].template is template_circle_common_tangent
    card = template_circle_common_tangent(_source())
    assert [(sp.part, sp.marks, sp.auto_marks) for sp in card.subparts] == [
        ("p", 2, 0),
        ("f", 3, 2),
        ("tangent", 4, 2),
        ("t", 3, 2),
        ("large_circle", 4, 2),
        ("translate", 4, 2),
    ]
    assert "fourth quadrant" in card.instruction
    assert card.graph_svg


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.circle_common_tangent import model

    return model(_eng().instantiate(circle_common_tangent.id, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in circle_common_tangent.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == [
        "p",
        "f",
        "tangent",
        "t",
        "large_circle",
        "translate",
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
    from content.problems.circle_common_tangent import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_a_wrong_f_is_followed_through_to_t_and_the_circle():
    # numbers only: F slipped by one unit in x. t and R² are worked honestly from
    # it, so they earn follow-through; the tangent does not read F and stays right
    from content.problems.circle_common_tangent import OPS
    from problem_instantiation_tool.model import check

    for seed in range(30):
        m = _model(seed)
        ans = m.answers()
        fx, fy = ans["F_x"] + 1, ans["F_y"]
        t = fx + fy * ans["tangent_m"]
        typed = dict(ans)
        typed["F_x"], typed["t"] = fx, t
        typed["large_r_sq"] = (fx - t) ** 2 + fy**2
        status = {v.name: v.status for v in check(m, OPS, typed)}
        assert status["F_x"] == "wrong" and status["F_y"] == "correct", seed
        for key in ("t", "large_r_sq"):
            assert status[key] in ("follow_through", "correct"), (seed, key)
        for key in ("tangent_m", "tangent_c", "m_GF"):
            assert status[key] == "correct", (seed, key)


def test_a_circle_that_cannot_fit_inside_raises():
    from content.problems.circle_common_tangent import OPS
    from content.steps.circle import NotInsideError

    with pytest.raises(NotInsideError):
        OPS["touch_internally"](centre_x=20, big=sympy.sqrt(20), small=sympy.sqrt(20))
