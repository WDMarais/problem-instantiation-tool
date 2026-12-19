"""
exponential_and_line (2023 Nov P1 Q4): f = b^x − c on a restricted domain, the
line h through its intercepts A and B, and g = f + c with its log inverse.

The generator's answers are never trusted: they are recomputed from what the card
prints (f, its domain, the distance x and the shift) by other routes. B by
stepping whole x until f changes sign; h from two points; the distance from
evaluating both at x₀ in floats; g⁻¹ checked by composing it with g at each
whole x of the domain; the domain of g⁻¹ by sampling g's ends and brackets. Every
mark is round-tripped through the verifier, and the F1 predicate is exercised
both ways. Numbers only.
"""

import math
import types

import sympy

from content.problems import exponential_and_line as module
from content.problems.exponential_and_line import exponential_and_line
from content.scope.exponential_and_line import exponential_and_line_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_X = sympy.Symbol("x")
_KEYS = ["q", "x_b", "m", "h_expr", "distance", "g_expr", "inv_domain", "g_inv"]


def _all(n=200):
    eng = Engine(
        registry=InMemoryRegistry({exponential_and_line.id: exponential_and_line})
    )
    return [(s, eng.instantiate(exponential_and_line.id, seed=s)) for s in range(n)]


def _solve(p) -> dict:
    f, dom, x0, shift = p["f_expr"], p["domain"], p["x0"], p["c"]
    fn = sympy.lambdify(_X, f)
    # B: the whole x where f is 0, found by stepping
    xb = next(x for x in range(-20, 21) if abs(fn(x)) < 1e-9)
    ay = fn(0)
    m = sympy.Rational(0 - round(ay), xb - 0)
    h = m * _X + round(ay)
    dist = abs(float(h.subs(_X, x0)) - fn(x0))
    g = sympy.expand(f + shift)
    gfn = sympy.lambdify(_X, g)
    lo, hi = float(dom.inf), float(dom.sup)
    ends = sorted([(gfn(lo), dom.left_open), (gfn(hi), dom.right_open)])
    return {
        "q": -shift,  # f + shift flattens to 0, so f flattens to −shift
        "x_b": xb,
        "m": m,
        "h_expr": h,
        "distance": dist,
        "g": g,
        "inv_ends": ends,
    }


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        ind = _solve(p)
        for key in ("q", "x_b", "m"):
            assert p[key] == ind[key], (seed, key, p[key], ind[key])
        assert sympy.expand(p["h_expr"] - ind["h_expr"]) == 0, seed
        assert math.isclose(float(p["distance"]), ind["distance"]), seed
        assert sympy.simplify(p["g_expr"] - ind["g"]) == 0, seed
        (lo, lo_open), (hi, hi_open) = ind["inv_ends"]
        s = p["inv_domain"]
        assert math.isclose(float(s.inf), lo) and math.isclose(float(s.sup), hi)
        assert (s.left_open, s.right_open) == (lo_open, hi_open), seed
        # g⁻¹ undoes g at every whole x of the domain
        ginv = sympy.lambdify(_X, p["g_inv"])
        gfn = sympy.lambdify(_X, ind["g"])
        dom = p["domain"]
        for x in range(int(dom.inf), int(dom.sup) + 1):
            assert math.isclose(ginv(gfn(x)), x, abs_tol=1e-9), (seed, x)


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P1 Q4: 2^x − 4 on [−2; 4), the distance at x = 1
    r = module._results(
        {
            "b": sympy.Integer(2),
            "c": 4,
            "x_b": 2,
            "domain": sympy.Interval.Ropen(-2, 4),
            "x0": 1,
        }
    )
    assert (r["q"], r["a_y"], r["m"]) == (-4, -3, sympy.Rational(3, 2))
    assert r["h_expr"] == sympy.Rational(3, 2) * _X - 3
    assert r["distance"] == sympy.Rational(1, 2)
    assert r["g_expr"] == 2**_X
    assert r["inv_domain"] == sympy.Interval.Ropen(sympy.Rational(1, 4), 16)
    assert sympy.simplify(r["g_inv"] - sympy.log(_X, 2)) == 0


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["b"] > 1 for p in ps} == {True, False}
    ends = {(bool(p["domain"].left_open), bool(p["domain"].right_open)) for p in ps}
    assert ends == {(a, b) for a in (True, False) for b in (True, False)}
    assert {int(p["b"]) if p["b"] > 1 else int(1 / p["b"]) for p in ps} == set(
        module.BASES
    )
    # h above f (x₀ between A and B, as the source's) and f above h both occur
    between = sum(bool(p["h_x0"] > p["f_x0"]) for p in ps)
    assert 0 < between < len(ps)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_its_mark():
    for seed, inst in _all(20):
        p = inst.params
        assert _rate(inst).marks_awarded == 8 == _rate(inst).marks_possible, seed
        assert _rate(inst, {"q": p["c"]}).marks_awarded == 7, seed
        assert _rate(inst, {"g_inv": p["g_expr"]}).marks_awarded == 7, seed
        # the domain of g⁻¹ with its brackets flipped
        s = p["inv_domain"]
        flipped = sympy.Interval(s.inf, s.sup, not s.left_open, not s.right_open)
        assert _rate(inst, {"inv_domain": flipped}).marks_awarded == 7, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert exponential_and_line_in_scope(inst) == [], seed


def _fake(f, domain, x0=1, c=4):
    return types.SimpleNamespace(
        params={"f_expr": f, "domain": domain, "x0": x0, "c": c}
    )


_SOURCE_DOMAIN = sympy.Interval.Ropen(-2, 4)


def test_predicate_accepts_the_source_construction():
    assert exponential_and_line_in_scope(_fake(2**_X - 4, _SOURCE_DOMAIN)) == []


def test_predicate_rejects_a_fractional_x_intercept():
    assert exponential_and_line_in_scope(_fake(2**_X - 5, _SOURCE_DOMAIN, c=5))


def test_predicate_rejects_a_domain_without_b():
    assert exponential_and_line_in_scope(_fake(2**_X - 4, sympy.Interval(-2, 1)))


def test_predicate_rejects_the_distance_at_an_intercept():
    assert exponential_and_line_in_scope(_fake(2**_X - 4, _SOURCE_DOMAIN, x0=2))


def test_predicate_rejects_a_graph_off_the_scale():
    assert exponential_and_line_in_scope(_fake(2**_X - 4, sympy.Interval(-2, 6)))


def test_the_card_prints_f_and_the_method():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.functions import template_exponential_and_line

    for _, inst in _all(60):
        p = inst.params
        card = template_exponential_and_line(p)
        assert "f(x) =" in card.instruction and r"x \in" in card.instruction
        lens = [len(sp.memo_steps) for sp in card.subparts]
        assert lens == [1, 2, 3, 3, 1, 2, 2], lens
        assert card.graph_svg and "<svg" in card.graph_svg
        # an open end of the domain is drawn as an open circle
        if p["domain"].left_open or p["domain"].right_open:
            assert 'fill="white"' in card.graph_svg
    assert PROBLEMS[exponential_and_line.id].template is template_exponential_and_line
