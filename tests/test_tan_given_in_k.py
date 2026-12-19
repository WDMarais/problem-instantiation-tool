"""
``tan_given_in_k`` (2025 Nov P2 5.1): tan θ = k; a co-function of 90° − θ, a
double-angle quotient over a disguised ±2 cos θ, and sin |2θ − 90°|, in terms of k.

The generator's answers are never trusted: the co-function is read off the
triangle, the quotient's multiple of cos θ comes from evaluating the printed
denominator in floats, and the compound angle goes by cos 2θ = (1 − k²)/(1 + k²)
(a different route from the generator's expansion). Every graded mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import copy
import functools
import math
import types

import sympy

from content.problems import tan_given_in_k as module
from content.problems.tan_given_in_k import K, tan_given_in_k
from content.scope.tan_given_in_k import tan_given_in_k_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in tan_given_in_k.verifier_spec]


def _eng():
    return Engine(registry=InMemoryRegistry({tan_given_in_k.id: tan_given_in_k}))


@functools.cache
def _all_params():
    eng = _eng()
    return [(s, eng.instantiate(tan_given_in_k.id, seed=s).params) for s in _SEEDS]


def _printed_denominator(p) -> float:
    """The quotient's denominator as printed, in floats at the half angle."""
    latex = module.DENOMINATORS[p["den_form"]][0]
    a = math.radians(p["half"])
    lead, rest = latex.split(" ", 1)  # "-2 + 4\sin^2 {a}" or "4\cos^2 {a} - 2"
    sq = {"sin": math.sin(a) ** 2, "cos": math.cos(a) ** 2}
    if "^2" in lead:  # the square term first: "4\cos^2 {a} - 2"
        coef, fn = int(lead.split("\\")[0]), lead.split("\\")[1][:3]
        const = int(rest.replace(" ", "").replace("{a}", ""))
        return coef * sq[fn] + const
    sign = -1 if rest.startswith("-") else 1
    term = rest[2:]  # "4\sin^2 {a}"
    coef, fn = int(term.split("\\")[0]), term.split("\\")[1][:3]
    return int(lead) + sign * coef * sq[fn]


def _solve(p):
    """The three answers from what the card prints: θ, the co-function and the
    printed denominator."""
    theta = p["theta"]
    hyp = sympy.sqrt(1 + K**2)
    cof = 1 / hyp if p["cof_fn"] == "sin" else K / hyp
    cos_t = math.cos(math.radians(theta))
    multiple = round(_printed_denominator(p) / cos_t)
    assert math.isclose(_printed_denominator(p), multiple * cos_t, abs_tol=1e-12)
    cos_2t = (1 - K**2) / (1 + K**2)
    # sin(2θ − 90°) = −cos 2θ; sin(90° − 2θ) = cos 2θ
    comp = -cos_2t if theta > 45 else cos_2t
    return cof, K / multiple, comp


def _same_in_k(a, b) -> bool:
    return sympy.simplify(sympy.sympify(a) - b) == 0


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        cof, quot, comp = _solve(p)
        assert _same_in_k(p["ans_cof"], cof), seed
        assert _same_in_k(p["ans_quot"], quot), seed
        assert _same_in_k(p["ans_comp"], comp), seed


def _figure(**drawn):
    """Params as the generator would store them, for a chosen draw."""
    p = {
        "k": K,
        "cof_angle": 90 - drawn["theta"],
        "half": drawn["theta"] // 2,
        "multiple": module.DENOMINATORS[drawn["den_form"]][1],
        "comp_angle": abs(2 * drawn["theta"] - 90),
        **drawn,
    }
    blank = module.model(
        {
            **p,
            **dict.fromkeys(("hyp", "sin", "cos", "ans_cof", "ans_quot", "ans_comp")),
        }
    )
    return {**p, **replay(blank, module.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2025 Nov P2 Q5.1: tan 50° = k gives cos 40° = k/√(k² + 1), the quotient at
    # a = 25° gives −k/2 and sin 10° = (k² − 1)/(k² + 1)
    got = _figure(theta=50, cof_fn="cos", den_form=0)
    assert _same_in_k(got["ans_cof"], K / sympy.sqrt(K**2 + 1))
    assert _same_in_k(got["ans_quot"], -K / 2)
    assert _same_in_k(got["ans_comp"], (K**2 - 1) / (K**2 + 1))
    assert got["comp_angle"] == 10


def test_draws_vary_the_angle_the_function_and_the_disguise():
    ps = [p for _, p in _all_params()]
    assert len({p["theta"] for p in ps}) >= 30
    assert {p["cof_fn"] for p in ps} == {"sin", "cos"}
    assert {p["den_form"] for p in ps} == set(range(len(module.DENOMINATORS)))
    assert any(p["theta"] > 45 for p in ps) and any(p["theta"] < 45 for p in ps)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(tan_given_in_k.id, seed=seed))
        assert r.marks_awarded == 2 == r.marks_possible, seed
    inst = eng.instantiate(tan_given_in_k.id, seed=0)
    p = inst.params
    # the other side of the triangle for the co-function
    other = K / p["hyp"] if p["ans_cof"] == 1 / p["hyp"] else 1 / p["hyp"]
    assert _rate(inst, {"ans_cof": other}).marks_awarded == 1
    # the sign of the disguised denominator lost
    assert _rate(inst, {"ans_quot": -p["ans_quot"]}).marks_awarded == 1


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_graded_ask_answers_its_parts_keys():
    by_part: dict[str, list[str]] = {}
    for s in tan_given_in_k.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in _all_params()[:20]:
        graded = [a for a in module.model(p).asks if a.answers]
        assert [a.key for a in graded] == list(by_part), seed
        for a in graded:
            assert list(a.answers) == by_part[a.key], (seed, a.key)


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = tan_given_in_k_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_rejects_a_special_angle():
    reasons = tan_given_in_k_in_scope(
        types.SimpleNamespace(params=_figure(theta=60, cof_fn="sin", den_form=1))
    )
    assert any("known value" in why for why in reasons), reasons


def test_predicate_rejects_a_repeated_angle():
    # θ = 30°: sin |60° − 90°| is sin 30°, the given angle again
    reasons = tan_given_in_k_in_scope(
        types.SimpleNamespace(params=_figure(theta=30, cof_fn="sin", den_form=1))
    )
    assert any("repeat" in why for why in reasons), reasons


def test_predicate_rejects_a_wrong_sign_in_the_quotient():
    p = _drawn().params
    reasons = tan_given_in_k_in_scope(_drawn(ans_quot=-p["ans_quot"]))
    assert any("ans_quot is" in why for why in reasons), reasons


def test_predicate_rejects_an_answer_not_in_k():
    reasons = tan_given_in_k_in_scope(_drawn(ans_comp=sympy.Rational(1, 2)))
    assert any("not written in terms of k" in why for why in reasons), reasons


def test_template_builds_three_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_tan_given_in_k

    for detail in ("full", "short"):
        for _, p in _all_params()[:30]:
            card = template_tan_given_in_k(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [2, 5, 4]
            assert [sp.auto_marks for sp in card.subparts] == [1, 1, 0]
            assert all(sp.memo_steps for sp in card.subparts)
            assert rf"\tan {p['theta']}^\circ = k" in card.instruction
    assert PROBLEMS[tan_given_in_k.id].template is template_tan_given_in_k
