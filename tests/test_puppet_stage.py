"""
``puppet_stage`` (2025 Nov P2 8): a vertical rectangle ABCD of a given area, AB : BC
= 1 : r, on the edge BC of a horizontal base with KB̂C = β and BK̂C = κ; AB (a
show-that), AC, KC, and KÂC given AB = BK.

The generator's answers are never trusted: they are recomputed in floats from what
the card prints (the area, r, β, κ) — AB from the area, Pythagoras, the sine rule
with KC to two decimals, the cosine rule with that KC — and κ is checked to make
BK = AB to within its rounding. Every graded mark is round-tripped through the
verifier, and the F1 predicate is exercised both ways. Numbers only.
"""

import copy
import functools
import math
import types
from collections import defaultdict

import sympy

from content.problems import puppet_stage as module
from content.problems.puppet_stage import puppet_stage
from content.scope.puppet_stage import puppet_stage_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in puppet_stage.verifier_spec]


def _eng():
    return Engine(registry=InMemoryRegistry({puppet_stage.id: puppet_stage}))


@functools.cache
def _all_params():
    eng = _eng()
    return [(s, eng.instantiate(puppet_stage.id, seed=s).params) for s in _SEEDS]


def _solve(p):
    """(AB, AC, KC, AK, KÂC) in floats from the printed area, r, β and κ."""
    ab = math.sqrt(p["area"] / p["r"])
    bc = p["r"] * ab
    beta, kappa = math.radians(p["beta"]), math.radians(float(p["kappa"]))
    ac = math.sqrt(ab * ab + bc * bc)
    kc = round(bc * math.sin(beta) / math.sin(kappa), 2)
    ak = ab * math.sqrt(2)
    kac = math.degrees(math.acos((ak * ak + ac * ac - kc * kc) / (2 * ak * ac)))
    return ab, ac, kc, ak, kac


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        ab, ac, kc, ak, kac = _solve(p)
        assert ab == int(ab) and p["ab"] == int(ab), seed
        assert math.isclose(float(p["answer_ac"]), ac, rel_tol=1e-12), seed
        assert float(p["answer_kc"]) == kc, seed
        assert math.isclose(float(p["answer_ak"]), ak, rel_tol=1e-12), seed
        assert abs(float(p["answer_kac"]) - kac) <= 0.005 + 1e-9, seed
        # κ is the base angle that makes BK = AB, to within its rounding
        bk = (
            p["r"]
            * ab
            * math.sin(math.radians(180 - p["beta"] - float(p["kappa"])))
            / math.sin(math.radians(float(p["kappa"])))
        )
        assert math.isclose(bk, ab, rel_tol=0.005), seed


def test_the_exact_answers_are_surds():
    for seed, p in _all_params()[:40]:
        ab, r = p["ab"], p["r"]
        assert sympy.simplify(p["answer_ac"] - ab * sympy.sqrt(1 + r * r)) == 0, seed
        assert sympy.simplify(p["answer_ak"] - ab * sympy.sqrt(2)) == 0, seed


def _figure(**drawn):
    blank = ProblemModel(
        "puppet_stage", module._givens(drawn), module._asks(defaultdict(lambda: None))
    )
    return {**drawn, **replay(blank, module.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2025 Nov P2 Q8: area 648, AB : BC = 1 : 2, β = 104°, κ = 52,6°; AB = 18,
    # AC = 18√5, KC = 43,97, AK = 18√2, KÂC = 80,6°
    kappa = module.base_angle(104, 2)
    assert kappa == sympy.Rational("52.6")
    got = _figure(area=648, r=2, beta=104, kappa=kappa)
    assert got["ab"] == 18
    assert sympy.simplify(got["answer_ac"] - 18 * sympy.sqrt(5)) == 0
    assert float(got["answer_kc"]) == 43.97
    assert sympy.simplify(got["answer_ak"] - 18 * sympy.sqrt(2)) == 0
    assert round(float(got["answer_kac"]), 1) == 80.6


def test_draws_vary_every_choice():
    ps = [p for _, p in _all_params()]
    assert {p["r"] for p in ps} == {2, 3}
    assert len({p["ab"] for p in ps}) == 19
    assert {p["beta"] for p in ps} == set(range(100, 131))  # obtuse, as the source


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_marks():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(puppet_stage.id, seed=seed))
        assert r.marks_awarded == 4 == r.marks_possible, seed
    inst = eng.instantiate(puppet_stage.id, seed=3)
    p = inst.params
    # AC as a calculator decimal is fine
    decimal = sympy.Float(float(p["answer_ac"]), 15)
    assert _rate(inst, {"answer_ac": decimal}).marks_awarded == 4
    # BC taken as the hypotenuse of ABK (AK = AB + BK) loses only AK
    assert _rate(inst, {"answer_ak": 2 * p["ab"]}).marks_awarded == 3
    # sin and cos swapped in the sine rule loses only KC
    beta, kappa = math.radians(p["beta"]), math.radians(float(p["kappa"]))
    wrong_kc = round(p["r"] * p["ab"] * math.cos(beta) / math.cos(kappa), 2)
    assert _rate(inst, {"answer_kc": wrong_kc}).marks_awarded == 3
    # a degree out on KÂC loses only that mark
    assert _rate(inst, {"answer_kac": p["answer_kac"] + 1}).marks_awarded == 3


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_graded_ask_answers_its_parts_keys():
    by_part: dict[str, list[str]] = {}
    for s in puppet_stage.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in _all_params()[:20]:
        graded = [a for a in module.model(p).asks if a.answers]
        assert [a.key for a in graded] == list(by_part), seed
        for a in graded:
            assert list(a.answers) == by_part[a.key], (seed, a.key)


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        assert puppet_stage_in_scope(types.SimpleNamespace(params=p)) == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    p.update(changes)
    return types.SimpleNamespace(params=p)


def _why(**changes):
    return puppet_stage_in_scope(_drawn(**changes))


def test_predicate_rejects_an_area_with_no_whole_side():
    p = _drawn().params
    reasons = _why(area=p["area"] + 1)
    assert any("not a whole number" in why for why in reasons), reasons


def test_predicate_rejects_a_kappa_that_breaks_bk_equal_ab():
    p = _drawn().params
    reasons = _why(kappa=p["kappa"] - 3)
    assert any("from the base, not AB" in why for why in reasons), reasons


def test_predicate_rejects_a_base_that_does_not_close():
    reasons = _why(beta=130, kappa=sympy.Rational(55))
    assert any("does not close" in why for why in reasons), reasons


def test_predicate_rejects_wrong_answers():
    p = _drawn().params
    assert any("AC =" in w for w in _why(answer_ac=p["answer_ac"] + 1))
    assert any(
        "KC =" in w for w in _why(answer_kc=p["answer_kc"] + sympy.Rational(1, 10))
    )
    assert any("KÂC =" in w for w in _why(answer_kac=p["answer_kac"] + 1))


def test_template_builds_four_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_puppet_stage

    for detail in ("full", "short"):
        for _, p in _all_params()[:20]:
            card = template_puppet_stage(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [2, 2, 2, 4]
            assert all(sp.memo_steps for sp in card.subparts)
            assert card.graph_svg
    assert PROBLEMS[puppet_stage.id].template is template_puppet_stage
