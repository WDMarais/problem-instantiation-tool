"""
``ap_trig_general_solution`` (2025 Nov P2 6.2): three terms from a·sin²x,
b·cos²x and (c/2)·sin 2x are the first three of an arithmetic sequence with
d ≠ 0; the general solution.

The generator's answers are never trusted: the solutions of 2·T₂ = T₁ + T₃ are
found by a sign-change scan over (0°; 180°) in floats (no quadratic in tan x),
the one where T₁ = T₂ is rejected, and tan of each root is matched to a small
fraction. Every graded mark is round-tripped through the verifier, and the F1
predicate is exercised both ways. Numbers only.
"""

import copy
import functools
import math
import types
from fractions import Fraction

import sympy

from content.problems import ap_trig_general_solution as module
from content.problems.ap_trig_general_solution import (
    SQUARES,
    ap_trig_general_solution,
)
from content.scope.ap_trig_general_solution import ap_trig_general_solution_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in ap_trig_general_solution.verifier_spec]


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {ap_trig_general_solution.id: ap_trig_general_solution}
        )
    )


@functools.cache
def _all_params():
    eng = _eng()
    return [
        (s, eng.instantiate(ap_trig_general_solution.id, seed=s).params) for s in _SEEDS
    ]


def _term(p, name, deg):
    """A printed term at x = deg: a sin²x, b cos²x or (c/2) sin 2x."""
    r = math.radians(deg)
    if name == "sin":
        return p["a"] * math.sin(r) ** 2
    if name == "cos":
        return p["b"] * math.cos(r) ** 2
    return p["c"] / 2 * math.sin(2 * r)


def _roots(f, lo=0.0, hi=180.0, n=7200):
    """The zeros of f on [lo; hi), by sign change then bisection."""
    out = []
    step = (hi - lo) / n
    for i in range(n):
        a, b = lo + i * step, lo + (i + 1) * step
        fa, fb = f(a), f(b)
        if fa == 0:
            out.append(a)
        elif fa * fb < 0:
            for _ in range(60):
                mid = (a + b) / 2
                if f(a) * f(mid) <= 0:
                    b = mid
                else:
                    a = mid
            out.append((a + b) / 2)
    return out


def _solve(p):
    """(the two tan values, x₀): from the printed terms, by a scan."""
    names = [p[k + "_name"] for k in ("first", "middle", "last")]

    def gap(deg):  # 2T₂ − T₁ − T₃
        t1, t2, t3 = (_term(p, n, deg) for n in names)
        return 2 * t2 - t1 - t3

    roots = _roots(gap)
    assert len(roots) == 2, (p, roots)
    tans = sorted(
        Fraction(math.tan(math.radians(x))).limit_denominator(20) for x in roots
    )
    kept = [
        x
        for x in roots
        if not math.isclose(_term(p, names[0], x), _term(p, names[1], x), abs_tol=1e-7)
    ]
    assert len(kept) == 1, (p, roots)
    return tans, round(kept[0], 2)


def _as_fractions(values):
    return sorted(
        Fraction(int(sympy.Rational(v).p), int(sympy.Rational(v).q)) for v in values
    )


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        tans, x0 = _solve(p)
        assert _as_fractions(p["answer_tans"]) == tans, seed
        assert math.isclose(p["answer_x"], x0, abs_tol=0.011), seed


def _figure(**drawn):
    """Params as the generator would store them, for a chosen draw."""
    blank = module.model(
        {
            **drawn,
            **dict.fromkeys(
                (
                    "quadratic",
                    "roots",
                    "tan_kept",
                    "tan_rejected",
                    "answer_tans",
                    "answer_x",
                )
            ),
        }
    )
    return {**drawn, **replay(blank, module.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2025 Nov P2 Q6.2: sin²x; cos²x; ½ sin 2x gives tan x = −2 or 1, the 1
    # rejected (d = 0), and x = 116,57° + k·180°
    got = _figure(a=1, b=1, c=1, first_name="sin", middle_name="cos", last_name="mixed")
    assert _as_fractions(got["answer_tans"]) == [Fraction(-2), Fraction(1)]
    assert got["tan_kept"] == -2 and got["tan_rejected"] == 1
    assert got["answer_x"] == 116.57
    assert _solve(got) == ([Fraction(-2), Fraction(1)], 116.57)


def test_draws_vary_the_squares_the_order_and_the_sign():
    ps = [p for _, p in _all_params()]
    assert {(p["a"], p["b"]) for p in ps} == set(SQUARES)
    assert {p["c"] > 0 for p in ps} == {True, False}
    assert {p["middle_name"] for p in ps} == {"sin", "cos"}
    assert len({(p["first_name"], p["middle_name"]) for p in ps}) == 4
    assert {p["answer_x"] > 90 for p in ps} == {True, False}


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals["answer_tans"] = set(vals["answer_tans"])
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(ap_trig_general_solution.id, seed=seed))
        assert r.marks_awarded == 2 == r.marks_possible, seed
    inst = eng.instantiate(ap_trig_general_solution.id, seed=0)
    p = inst.params
    # one tan value's sign lost
    slip = {-p["tan_kept"], p["tan_rejected"]}
    assert _rate(inst, {"answer_tans": slip}).marks_awarded == 1
    # the reference angle given as x₀
    ref = round(math.degrees(math.atan(abs(float(p["tan_kept"])))), 2)
    if ref != p["answer_x"]:
        assert _rate(inst, {"answer_x": ref}).marks_awarded == 1


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_graded_ask_answers_its_parts_keys():
    by_part: dict[str, list[str]] = {}
    for s in ap_trig_general_solution.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in _all_params()[:20]:
        graded = [a for a in module.model(p).asks if a.answers]
        assert [a.key for a in graded] == list(by_part), seed
        for a in graded:
            assert list(a.answers) == by_part[a.key], (seed, a.key)


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = ap_trig_general_solution_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_rejects_the_sin_2x_term_in_the_middle():
    reasons = ap_trig_general_solution_in_scope(
        _drawn(first_name="sin", middle_name="mixed", last_name="cos")
    )
    assert any("double root" in why for why in reasons), reasons


def test_predicate_rejects_a_tan_value_that_is_no_solution():
    p = _drawn().params
    bad = [p["tan_rejected"], p["tan_kept"] + 1]
    reasons = ap_trig_general_solution_in_scope(_drawn(answer_tans=bad))
    assert any("does not make the terms a sequence" in why for why in reasons)


def test_predicate_rejects_an_x0_out_of_range():
    p = _drawn().params
    reasons = ap_trig_general_solution_in_scope(_drawn(answer_x=p["answer_x"] + 180))
    assert any("not in (0°; 180°)" in why for why in reasons), reasons


def test_predicate_rejects_an_x0_at_the_d_zero_root():
    p = _drawn().params
    t = float(p["tan_rejected"])
    x = round(math.degrees(math.atan(t)) % 180, 2)
    reasons = ap_trig_general_solution_in_scope(_drawn(answer_x=x))
    assert any(f"is not {p['tan_kept']}" in why for why in reasons), reasons


def test_template_prints_the_terms_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_ap_trig_general_solution

    for _, p in _all_params()[:30]:
        card = template_ap_trig_general_solution(p)
        assert card.instruction.count(r"\sin 2x") == 1
        assert r"\cos^2 x" in card.instruction and r"\sin^2 x" in card.instruction
        assert r"k \cdot 180^\circ" in card.worked_steps[-1]
        short = template_ap_trig_general_solution(p, detail="short")
        assert short.worked_steps == card.worked_steps[-1:]
    assert (
        PROBLEMS[ap_trig_general_solution.id].template
        is template_ap_trig_general_solution
    )
