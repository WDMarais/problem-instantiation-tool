"""
terminal_arm_compound (2024 Nov P2 Q5.1): P(x; y) on the terminal arm of A, and
sin B or cos B on an interval. The answers are checked against an independent
solve: A from atan2 of the printed point, B as the one angle in the printed
interval with the given ratio (found by scanning whole degrees and refining), then
every asked ratio evaluated in floats. Then the exact form, the grader with
follow-through, the model and the card. Numbers only.
"""

import math

import pytest
import sympy
from answer_entry import calc_decimal, exact_at

from content.problems import terminal_arm_compound as module
from content.problems.terminal_arm_compound import terminal_arm_compound
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [s["param_key"] for s in terminal_arm_compound.verifier_spec]
_FN = {"sin": math.sin, "cos": math.cos}


def _eng():
    return Engine(
        registry=InMemoryRegistry({terminal_arm_compound.id: terminal_arm_compound})
    )


def _all_params(n=300):
    eng = _eng()
    return [
        (seed, eng.instantiate(terminal_arm_compound.id, seed=seed).params)
        for seed in range(n)
    ]


def _b_angles(p) -> list[float]:
    """Every angle in (lo°; hi°) where the given ratio of B takes its value."""
    v, f = float(p["value_b"]), _FN[p["fn_b"]]
    out = []
    for d in range(p["lo"], p["hi"]):
        a, b = math.radians(d), math.radians(d + 1)
        ga, gb = f(a) - v, f(b) - v
        if ga == 0 or ga * gb < 0:
            for _ in range(60):
                m = (a + b) / 2
                if (f(a) - v) * (f(m) - v) <= 0:
                    b = m
                else:
                    a = m
            out.append(a)
    return [x for x in out if p["lo"] < math.degrees(x) < p["hi"]]


def test_the_answers_are_the_ratios_of_the_drawn_a_and_the_one_b():
    for seed, p in _all_params():
        A = math.atan2(p["y"], p["x"])
        bs = _b_angles(p)
        assert len(bs) == 1, (seed, bs)
        B = bs[0]
        assert float(p["answer_ratio"]) == pytest.approx(_FN[p["fn1"]](A)), seed
        assert float(p["answer_double"]) == pytest.approx(
            _FN[p["dbl"]](2 * A), abs=1e-12
        ), seed
        assert float(p["answer_compound"]) == pytest.approx(
            _FN[p["comp_fn"]](A + p["op"] * B), abs=1e-9
        ), seed


def test_answers_are_exact_fractions_and_r_is_whole():
    for seed, p in _all_params():
        assert p["r"].is_Integer, seed
        for key in _KEYS:
            assert p[key].is_Rational, (seed, key)


def test_draws_reach_every_shape():
    ps = [p for _, p in _all_params(600)]
    quads = {(p["x"] > 0, p["y"] > 0) for p in ps}
    assert len(quads) == 4
    assert {(p["fn1"], p["dbl"]) for p in ps} == {
        (a, b) for a in ("sin", "cos") for b in ("sin", "cos")
    }
    assert {(p["comp_fn"], p["op"]) for p in ps} == {
        (f, o) for f in ("sin", "cos") for o in (1, -1)
    }
    assert {(p["lo"], p["hi"]) for p in ps} == set(module.INTERVALS)
    assert {p["fn_b"] for p in ps} == {"sin", "cos"}


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_exact_answers_score_eight_and_a_decimal_loses_its_part():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(terminal_arm_compound.id, seed=seed))
        assert r.marks_awarded == 8 == r.marks_possible, seed
    inst = eng.instantiate(terminal_arm_compound.id, seed=1)
    assert not exact_at(inst.params["answer_compound"])
    typed = calc_decimal(inst.params["answer_compound"])
    assert _rate(inst, {"answer_compound": typed}).marks_awarded == 4


def test_a_wrong_sign_on_the_first_ratio_is_followed_through():
    for seed, p in _all_params(40):
        m = module.model(p)
        slip = -p["answer_ratio"]
        other = p["other_a"]
        sa, ca = (slip, other) if p["fn1"] == "sin" else (other, slip)
        dbl = ca**2 - sa**2 if p["dbl"] == "cos" else 2 * sa * ca
        status = {
            v.name: v.status
            for v in check(
                m,
                module.OPS,
                {
                    "answer_ratio": slip,
                    "answer_double": dbl,
                    "answer_compound": p["answer_compound"],
                },
            )
        }
        assert status["answer_ratio"] == "wrong", seed
        # cos 2A with only a sign slip comes out the same: right either way
        assert status["answer_double"] in ("follow_through", "correct"), seed


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(60):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    spec = terminal_arm_compound.verifier_spec
    for seed, p in _all_params(20):
        m = module.model(p)
        assert [a.key for a in m.asks] == [s["part"] for s in spec]
        assert [k for a in m.asks for k in a.answers] == _KEYS
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


# --- the card ---------------------------------------------------------------


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_builds_three_parts_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_terminal_arm_compound

    for _, p in _all_params(60):
        card = template_terminal_arm_compound(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [2, 2, 4]
        assert [sp.auto_marks for sp in card.subparts] == [2, 2, 4]
        assert card.graph_svg and f"P({p['x']}; {p['y']})" in card.graph_svg
        for sp, key in zip(card.subparts, _KEYS):
            assert sp.memo_steps[-1].endswith(sympy.latex(p[key])), key
    assert PROBLEMS[terminal_arm_compound.id].template is template_terminal_arm_compound
