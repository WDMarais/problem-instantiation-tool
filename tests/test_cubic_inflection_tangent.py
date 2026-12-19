"""
Calculus — ``cubic_inflection_tangent`` (2023 Nov P1 Q8: a cubic with a turning
point on the x-axis, printed expanded and factorised).

The generator's answers are never trusted: from the printed f alone, the turning
points are found without differentiating by rule (f's own values, from a coarse
search refined by neighbours), k is checked by counting f(x) = k's real roots
either side of each end, the tangent by dividing f minus the line by (x − x₀)²
with x₀ where the second differences change sign, and the angle by its tangent.
Every mark is round-tripped through the verifier, the model is replayed, and the
F1 predicate is exercised both ways. Numbers only.
"""

import math
import re
import types

import sympy

from content.problems import cubic_inflection_tangent as module
from content.problems.cubic_double_root import STEMS
from content.problems.cubic_inflection_tangent import cubic_inflection_tangent
from content.scope.cubic_inflection_tangent import cubic_inflection_tangent_in_scope
from content.steps.cubic import NotOneRootError, in_order
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [
    "stationary_x",
    "tp_coords",
    "k_set",
    "inflection_x",
    "inflection_y",
    "m",
    "tangent_rhs",
    "inclination",
]
_SEEDS = range(150)
_x = sympy.Symbol("x")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {cubic_inflection_tangent.id: cubic_inflection_tangent}
        )
    )


def _params():
    eng = _eng()
    for seed in _SEEDS:
        yield seed, eng.instantiate(cubic_inflection_tangent.id, seed=seed).params


def _turning_points(f):
    """Whole x where f beats both neighbours a hundredth away: a cubic's turning
    points, found from its values alone (the draws keep them whole, within ±12)."""
    eps = sympy.Rational(1, 100)
    found = set()
    for k in range(-12, 13):
        y = f.subs(_x, k)
        if (f.subs(_x, k - eps) - y) * (f.subs(_x, k + eps) - y) > 0:
            found.add((k, y))
    return found


def _inflection(f):
    """The whole x where f's second differences change sign and vanish."""

    def bend(c):
        return f.subs(_x, c - 1) - 2 * f.subs(_x, c) + f.subs(_x, c + 1)

    (xi,) = [
        c for c in range(-12, 13) if bend(c) == 0 and bend(c - 1) * bend(c + 1) < 0
    ]
    return xi


def test_every_answer_matches_an_independent_solve():
    for seed, p in _params():
        f = p["f_expanded"]
        tps = _turning_points(f)
        assert tps == set(p["tp_coords"]), seed
        assert {x0 for x0, _ in tps} == set(p["stationary_x"]), seed
        (lo, hi) = sorted(y for _, y in tps)
        assert p["k_set"] == sympy.Interval.open(lo, hi), seed
        xi = _inflection(f)
        assert (xi, f.subs(_x, xi)) == (p["inflection_x"], p["inflection_y"]), seed
        line = p["tangent_rhs"]
        assert sympy.rem(sympy.expand(f - line), (_x - xi) ** 2, _x) == 0, seed
        m = sympy.Poly(line, _x).coeff_monomial(_x)
        assert m == p["m"], seed
        theta = p["inclination"]
        assert 0 < theta < 180 and abs(math.tan(math.radians(theta)) - m) < 0.05 * (
            1 + m * m
        ), seed


def test_the_k_range_is_where_three_roots_meet():
    for seed, p in list(_params())[:40]:
        f, ks = p["f_expanded"], p["k_set"]
        for k in range(ks.start - 2, ks.end + 3):
            for kk in (k, k + sympy.Rational(1, 2)):
                roots = sympy.Poly(f - kk, _x).real_roots()
                three = len(set(roots)) == 3
                assert (kk in ks) == three, (seed, kk)


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P1 Q8: f = −x³ + 6x² − 9x + 4 = (x − 1)²(−x + 4) (numbers only)
    f = -(_x**3) + 6 * _x**2 - 9 * _x + 4
    assert sympy.expand(-((_x - 1) ** 2) * (_x - 4) - f) == 0
    assert (-1, 1, 4) in STEMS
    assert _turning_points(f) == {(1, 0), (3, 4)}
    assert _inflection(f) == 2 and f.subs(_x, 2) == 2
    assert sympy.diff(f, _x).subs(_x, 2) == 3
    p = {
        "a": -1,
        "r": 1,
        "s": 4,
        "f_expanded": sympy.expand(f),
        "stationary_x": frozenset((1, 3)),
        "tp_coords": frozenset(((1, 0), (3, 4))),
        "k_set": sympy.Interval.open(0, 4),
        "inflection_x": 2,
        "inflection_y": 2,
        "m": 3,
        "tangent_rhs": 3 * _x - 4,
        "inclination": 71.57,
    }
    m = module.model(p)
    got = replay(m, module.OPS)
    assert all(same(got[k], v) for k, v in m.results().items())


def test_draws_exercise_variety():
    ps = [p for _, p in _params()]
    assert len({(p["a"], p["r"], p["s"]) for p in ps}) > 40
    assert {p["a"] for p in ps} == {-2, -1, 1, 2}
    assert {p["m"] > 0 for p in ps} == {True, False}  # acute and obtuse angles


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_marks():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(cubic_inflection_tangent.id, seed=seed))
        assert r.marks_awarded == 10 == r.marks_possible, seed
    inst = eng.instantiate(cubic_inflection_tangent.id, seed=4)
    p = inst.params
    # the acute angle from a negative gradient (tan⁻¹ m without the 180°)
    neg = next(
        i
        for s in _SEEDS
        if (i := eng.instantiate(cubic_inflection_tangent.id, seed=s)).params["m"] < 0
    )
    raw = round(math.degrees(math.atan(neg.params["m"])), 2)
    assert _rate(neg, {"inclination": raw}).marks_awarded == 9
    # k's range closed at the ends
    lo, hi = p["k_set"].start, p["k_set"].end
    closed = sympy.Interval(lo, hi)
    assert _rate(inst, {"k_set": closed}).marks_awarded < 10


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in list(_params())[:60]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in cubic_inflection_tangent.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in list(_params())[:20]:
        m = module.model(p)
        assert [a.key for a in m.asks] == list(by_part), seed
        for a in m.asks:
            assert list(a.answers) == by_part[a.key], (seed, a.key)
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


def test_a_slip_in_the_gradient_is_followed_through_to_the_line_and_angle():
    # numbers only: f′ at the inflection with its sign dropped; the line through
    # the point with that gradient, and that line's angle, earn follow-through
    _, p = next(_params())
    m = module.model(p)
    wrong = -p["m"]
    xi, yi = p["inflection_x"], p["inflection_y"]
    from content.steps import lines

    typed = {
        "m": wrong,
        "tangent_rhs": wrong * _x + yi - wrong * xi,
        "inclination": round(lines.inclination(wrong), 2),
    }
    status = {
        (v.ask, v.name): v.status
        for v in check(m, module.OPS, typed)
        if v.name in typed
    }
    assert status[("tangent", "m")] == "wrong"
    assert status[("tangent", "tangent_rhs")] == "follow_through"
    assert status[("inclination", "inclination")] == "follow_through"


def test_in_order_refuses_anything_but_two():
    assert in_order(frozenset((3, -1))) == (-1, 3)
    try:
        in_order(frozenset((2,)))
    except NotOneRootError:
        pass
    else:
        raise AssertionError("in_order took one root")


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(cubic_inflection_tangent.id, seed=seed)
        assert cubic_inflection_tangent_in_scope(inst) == [], seed


def _stem(a, r, s, f=None):
    f = sympy.expand(a * (_x - r) ** 2 * (_x - s)) if f is None else f
    return types.SimpleNamespace(params={"a": a, "r": r, "s": s, "f_expanded": f})


def test_predicate_accepts_the_source_construction():
    assert cubic_inflection_tangent_in_scope(_stem(-1, 1, 4)) == []


def test_predicate_rejects_forms_that_disagree():
    (why,) = cubic_inflection_tangent_in_scope(
        _stem(-1, 1, 4, f=-(_x**3) + 6 * _x**2 - 9 * _x + 5)
    )
    assert "differ" in why


def test_predicate_rejects_a_fractional_turning_point_and_inflection():
    # roots one apart: the other turning point (1 + 2·2)/3 and the inflection
    # (2 + 2)/3 are thirds
    reasons = cubic_inflection_tangent_in_scope(_stem(1, 1, 2))
    assert any("not two whole" in why for why in reasons)
    assert any("not whole" in why for why in reasons)


def test_predicate_rejects_a_cubic_without_two_turning_points():
    # a triple root: f′ = 3(x − 1)², one stationary point, a flat inflection
    f = sympy.expand((_x - 1) ** 3)
    reasons = cubic_inflection_tangent_in_scope(
        types.SimpleNamespace(params={"a": 1, "r": 1, "s": 1, "f_expanded": f})
    )
    assert any("not two whole" in why for why in reasons)
    assert any("flat" in why for why in reasons)


# --- template + registration ------------------------------------------------


def test_template_builds_five_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.calculus import template_cubic_inflection_tangent

    _, p = next(_params())
    for detail in ("full", "short"):
        card = template_cubic_inflection_tangent(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [4, 4, 2, 6, 2]
        assert [sp.auto_marks for sp in card.subparts] == [3, 0, 2, 4, 1]
        assert all(sp.memo_steps for sp in card.subparts)
    assert (
        PROBLEMS[cubic_inflection_tangent.id].template
        is template_cubic_inflection_tangent
    )


# --- 8.2, the sketch (hand-marked) ---------------------------------------------


def test_the_sketch_labels_every_landmark_of_the_printed_f():

    from worksheets.templates.calculus import template_cubic_inflection_tangent

    seen_on_axis = False
    for seed, p in _params():
        card = template_cubic_inflection_tangent(p)
        f = p["f_expanded"]  # the given, printed as the stem
        assert sympy.latex(f) in card.display_math, seed
        sketch = card.subparts[1]
        assert sketch.suffix == "2" and sketch.auto_marks == 0, seed
        roots = {int(r) for r in sympy.solve(f, _x)}
        want = {(r, 0) for r in roots} | {(0, int(f.subs(_x, 0)))}
        want |= {(int(t), int(y)) for t, y in _turning_points(f)}
        drawn = {
            (int(a), int(b))
            for a, b in re.findall(r">\((-?\d+); (-?\d+)\)</text>", sketch.memo_svg)
        }
        assert drawn == want, seed
        seen_on_axis |= len(want) == 4  # the other turning point is the y-intercept
        # the double root is named as the one the curve touches
        (double,) = [r for r in roots if sympy.diff(f, _x).subs(_x, r) == 0]
        assert rf"x = {double}\ (\text{{double — touches}})" in sketch.memo_steps[1]
    assert seen_on_axis


def _multiply_out(line):
    """The factorised line of 8.1's memo, multiplied out: ``x(x - 2) = 0`` or
    ``(x - 1)(x + 3) = 0``."""
    left = line.split("=")[0].replace(" ", "")
    factors = re.fullmatch(r"(x|\(x[+-]\d+\))\((x[+-]\d+)\)", left)
    assert factors, line
    return sympy.expand(
        sympy.sympify(factors.group(1)) * sympy.sympify(factors.group(2))
    )


def test_the_factorised_derivative_is_written_as_it_would_be_by_hand():
    from worksheets.templates.calculus import template_cubic_inflection_tangent

    seen_zero = False
    for seed, p in _params():
        f = p["f_expanded"]
        line = template_cubic_inflection_tangent(p).subparts[0].memo_steps[2]
        # monic f′, from the printed f: its roots are the turning points' x
        monic = sympy.expand(sympy.diff(f, _x) / sympy.Poly(f, _x).LC() / 3)
        assert _multiply_out(line) == monic, seed
        assert "+ 0" not in line and "- 0" not in line, seed
        seen_zero |= line.startswith("x(")
    assert seen_zero
