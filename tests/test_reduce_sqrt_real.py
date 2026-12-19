"""
``reduce_sqrt_real`` (2025 Nov P2 5.2): E, a quotient of three reduction factors
(one past a whole turn), simplified to one ratio; then where √E is real on
[0°; 360°].

The generator's answers are never trusted: the ratio is found by evaluating the
printed E (as sympy's own sin and cos of the real angles) against ± sin x and
± cos x, and the set is checked point by point, exactly at every multiple of 15°
(every quadrant boundary among them) and in floats at every half-degree, against
"E is defined and E ≥ 0". Every mark is round-tripped through the verifier, and
the F1 predicate is exercised both ways. Numbers only.
"""

import copy
import functools
import math
import types
from collections import defaultdict

import sympy

from content.problems import reduce_sqrt_real as module
from content.problems.reduce_sqrt_real import reduce_sqrt_real
from content.scope.reduce_sqrt_real import reduce_sqrt_real_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in reduce_sqrt_real.verifier_spec]
_x = sympy.Symbol("x")
_FN = {"sin": sympy.sin, "cos": sympy.cos}


def _eng():
    return Engine(registry=InMemoryRegistry({reduce_sqrt_real.id: reduce_sqrt_real}))


@functools.cache
def _all_params():
    eng = _eng()
    return [(s, eng.instantiate(reduce_sqrt_real.id, seed=s).params) for s in _SEEDS]


def _factors(p):
    return [(p[f"{f}_fn"], p[f"{f}_base"], p[f"{f}_sign"]) for f in module.FACTORS]


def _printed(p, deg):
    """The printed factors at x = deg (degrees), exactly."""
    return [
        _FN[fn](sympy.pi * sympy.Rational(base + sign * deg, 180))
        for fn, base, sign in _factors(p)
    ]


def _ratio(p):
    """The one of ± sin x, ± cos x that E agrees with at five generic angles
    (in floats: exact sin 17° and the like do not simplify)."""
    for cand in (sympy.sin(_x), -sympy.sin(_x), sympy.cos(_x), -sympy.cos(_x)):
        ok = True
        for deg in (17, 103, 199, 251, 331):
            a, b, c = _printed(p, deg)
            want = float(cand.subs(_x, sympy.pi * deg / 180))
            if not math.isclose(float(a * b / c), want):
                ok = False
                break
        if ok:
            return cand
    raise AssertionError("E is none of ± sin x, ± cos x")


def _should_be_in(p, deg) -> bool:
    a, b, c = _printed(p, deg)
    if c == 0:
        return False
    return bool(a * b / c >= 0)


def _float_should_be_in(p, deg) -> bool:
    vals = [
        {"sin": math.sin, "cos": math.cos}[fn](math.radians(base + sign * deg))
        for fn, base, sign in _factors(p)
    ]
    a, b, c = (0.0 if abs(v) < 1e-9 else v for v in vals)
    return c != 0 and a * b / c >= 0


def test_every_ratio_matches_an_independent_solve():
    for seed, p in _all_params():
        assert sympy.simplify(p["answer_simplify"] - _ratio(p)) == 0, seed


def test_every_set_holds_exactly_where_the_root_is_real():
    for seed, p in _all_params():
        got = p["answer_real"]
        for deg in range(0, 361, 15):
            assert (got.contains(deg) is sympy.true) == _should_be_in(p, deg), (
                seed,
                deg,
            )
    for seed, p in _all_params()[:8]:
        got = p["answer_real"]
        for step in range(721):
            deg = sympy.Rational(step, 2)
            assert (got.contains(deg) is sympy.true) == _float_should_be_in(
                p, float(deg)
            ), (seed, deg)


def _figure(*factors):
    drawn = {}
    for f, (fn, base, sign) in zip(module.FACTORS, factors):
        drawn |= {f"{f}_fn": fn, f"{f}_base": base, f"{f}_sign": sign}
    blank = ProblemModel(
        "reduce_sqrt_real",
        module._givens(drawn),
        module._asks(defaultdict(lambda: None)),
    )
    return {**drawn, **replay(blank, module.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2025 Nov P2 Q5.2: sin(540° + x)·cos(90° + x) / sin(−x) = −sin x, and the
    # root is real for 180° < x < 360°
    got = _figure(("sin", 540, 1), ("cos", 90, 1), ("sin", 0, -1))
    assert got["answer_simplify"] == -sympy.sin(_x)
    assert got["answer_real"] == sympy.Interval.open(180, 360)


def test_an_isolated_zero_of_the_ratio_is_kept():
    # E = −sin x over a cos: E = 0 at x = 0°, where E is defined, so 0° is in
    got = _figure(("sin", 540, 1), ("cos", 360, 1), ("cos", 360, 1))
    assert got["answer_real"].contains(0) is sympy.true
    assert got["answer_real"].contains(90) is sympy.false


def test_draws_vary_the_ratio_the_sign_and_the_denominator():
    ps = [p for _, p in _all_params()]
    assert {str(p["answer_simplify"]) for p in ps} == {
        "sin(x)",
        "-sin(x)",
        "cos(x)",
        "-cos(x)",
    }
    assert {p["r_f3"].has(module.S) for p in ps} == {True, False}
    assert all(max(b for _, b, _ in _factors(p)) > 360 for p in ps)
    assert any(any(b == 0 for _, b, _ in _factors(p)) for p in ps)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_marks():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(reduce_sqrt_real.id, seed=seed))
        assert r.marks_awarded == 3 == r.marks_possible, seed
    inst = eng.instantiate(reduce_sqrt_real.id, seed=0)
    p = inst.params
    # the sign of a reduction lost
    assert _rate(inst, {"answer_simplify": -p["answer_simplify"]}).marks_awarded == 2
    # the region where the ratio is ≥ 0, without leaving out where E is undefined
    assert _rate(inst, {"answer_real": p["region"]}).marks_awarded == 1


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in reduce_sqrt_real.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in _all_params()[:20]:
        m = module.model(p)
        assert [a.key for a in m.asks] == list(by_part), seed
        for a in m.asks:
            assert list(a.answers) == by_part[a.key], (seed, a.key)


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = reduce_sqrt_real_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_rejects_no_whole_turn():
    p = _figure(("sin", 180, 1), ("cos", 90, 1), ("sin", 0, -1))
    reasons = reduce_sqrt_real_in_scope(types.SimpleNamespace(params=p))
    assert any("no whole turn" in why for why in reasons), reasons


def test_predicate_rejects_a_set_that_keeps_an_undefined_point():
    p = _drawn().params
    reasons = reduce_sqrt_real_in_scope(_drawn(answer_real=p["region"]))
    assert any("undefined there" in why for why in reasons), reasons


def test_predicate_rejects_a_wrong_ratio():
    p = _drawn().params
    reasons = reduce_sqrt_real_in_scope(_drawn(answer_simplify=-p["answer_simplify"]))
    assert any("at x =" in why for why in reasons), reasons


def test_predicate_rejects_two_ratios_left():
    reasons = reduce_sqrt_real_in_scope(
        _drawn(answer_simplify=sympy.sin(_x) * sympy.cos(_x))
    )
    assert any("not a single ratio" in why for why in reasons), reasons


def test_template_builds_two_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_reduce_sqrt_real

    for detail in ("full", "short"):
        for _, p in _all_params()[:30]:
            card = template_reduce_sqrt_real(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [4, 2]
            assert [sp.auto_marks for sp in card.subparts] == [1, 2]
            assert all(sp.memo_steps for sp in card.subparts)
    assert PROBLEMS[reduce_sqrt_real.id].template is template_reduce_sqrt_real
