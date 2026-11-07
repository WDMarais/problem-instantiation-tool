"""
tan_and_double_angle (2024 Nov P2 Q7): f = t·tan x on [−180°; 180°] and
g = 1 ± cos 2x. The answers are checked against an independent solve: the
asymptote as where cos x = 0, f's sign set by sampling tan on a fine grid, g's
period by shifting it, and the meeting points of f and g by searching for where
f − g reaches 0 (where the graphs touch, f − g does not change sign); then the
printed equation is checked against f = g; then the grader, the model and the card.
Numbers only.
"""

import math

import pytest
import sympy

from content.problems import tan_and_double_angle as module
from content.problems.tan_and_double_angle import HALVES, tan_and_double_angle
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [s["param_key"] for s in tan_and_double_angle.verifier_spec]


def _eng():
    return Engine(
        registry=InMemoryRegistry({tan_and_double_angle.id: tan_and_double_angle})
    )


def _all_params(n=200):
    eng = _eng()
    return [
        (seed, eng.instantiate(tan_and_double_angle.id, seed=seed).params)
        for seed in range(n)
    ]


def _tan(x):
    return math.tan(math.radians(x))


def _g(p, x):
    return 1 + p["g_sign"] * math.cos(math.radians(2 * x))


def _pieces(s):
    parts = s.args if isinstance(s, sympy.Union) else (s,)
    out = []
    for piece in parts:
        if isinstance(piece, sympy.FiniteSet):
            out += [(float(x), float(x), False, False) for x in piece]
        else:
            out.append(
                (
                    float(piece.start),
                    float(piece.end),
                    piece.left_open,
                    piece.right_open,
                )
            )
    return out


def _inside(pieces, x):
    return any(
        (lo < x if lo_open else lo <= x) and (x < hi if hi_open else x <= hi)
        for lo, hi, lo_open, hi_open in pieces
    )


def test_the_asymptote_and_period_are_where_the_curves_say():
    for seed, p in _all_params():
        lo, hi = HALVES[p["asym_half"]]
        x = int(p["answer_asymptote"])
        assert lo <= x <= hi and abs(math.cos(math.radians(x))) < 1e-12, seed
        period = int(p["answer_period"])
        assert all(
            _g(p, x + period) == pytest.approx(_g(p, x)) for x in (-37.1, 12.3, 88.8)
        ), seed
        assert _g(p, 37.1 + period / 2) != pytest.approx(_g(p, 37.1)), seed


def test_the_sign_set_is_where_f_has_that_sign():
    for seed, p in _all_params():
        lo, hi = HALVES[p["sign_half"]]
        sign = -1 if p["sign_rel"] == "le" else 1
        pieces = _pieces(p["answer_sign"])
        grid = [lo + 0.13 + 0.25 * i for i in range(int((hi - lo) / 0.25))]
        grid = [x for x in grid if abs(abs(x) - 90) > 0.2]
        assert all(_inside(pieces, x) == (sign * p["t"] * _tan(x) > 0) for x in grid), (
            seed
        )
        # the zeros are in, the asymptote is out
        for x in (lo, hi):
            assert _inside(pieces, x), seed
        assert not _inside(pieces, (lo + hi) / 2), seed


def test_the_graphs_meet_where_the_memo_says():
    for seed, p in _all_params(40):

        def h(x):
            return p["t"] * _tan(x) - _g(p, x)

        grid = [x / 20 for x in range(-1799, 1800)]  # (−90°; 90°), every 0,05°
        size = [abs(h(x)) for x in grid]
        dips = [
            grid[i]
            for i in range(1, len(grid) - 1)
            if size[i] <= size[i - 1] and size[i] <= size[i + 1] and size[i] < 1e-6
        ]
        clusters = sorted({round(x) for x in dips})
        assert clusters == list(p["meets"]), seed


def test_the_printed_equation_is_f_equals_g_rearranged():
    # 2cos³x − t·sin x = 0 (1 + cos 2x) or 2sin²x·cos x − t·sin x = 0 (1 − cos 2x)
    # divided by cos x is t·tan x = g(x) wherever cos x ≠ 0
    for seed, p in _all_params(40):
        t = p["t"]
        for x in (-71.3, -20.2, 33.3, 61.9):
            c, s = math.cos(math.radians(x)), math.sin(math.radians(x))
            lhs = 2 * c**3 if p["g_sign"] == 1 else 2 * s**2 * c
            assert (lhs - t * s) / c == pytest.approx(_g(p, x) - t * _tan(x)), seed


def test_draws_reach_every_shape():
    ps = [p for _, p in _all_params(300)]
    shapes = {
        (p["t"], p["g_sign"], p["asym_half"], p["sign_half"], p["sign_rel"]) for p in ps
    }
    assert len(shapes) == 32
    # t = −1 with ≤ is t = 1 with ≥, so the sign sets come in two halves × two
    assert len({p["answer_sign"] for p in ps}) == 4


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_four_and_a_slip_loses_only_its_marks():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(tan_and_double_angle.id, seed=seed))
        assert r.marks_awarded == 4 == r.marks_possible, seed
    inst = eng.instantiate(tan_and_double_angle.id, seed=0)
    p = inst.params
    assert _rate(inst, {"answer_asymptote": -p["answer_asymptote"]}).marks_awarded == 3
    # the open piece without its zero: the source's (−90°; 0°) for (−90°; 0°]
    lo, hi = HALVES[p["sign_half"]]
    no_zeros = p["answer_sign"] - sympy.FiniteSet(lo, hi)
    assert _rate(inst, {"answer_sign": no_zeros}).marks_awarded == 2
    assert _rate(inst, {"answer_period": 360}).marks_awarded == 3


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params(40):
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    spec = tan_and_double_angle.verifier_spec
    for seed, p in _all_params(20):
        m = module.model(p)
        assert [a.key for a in m.asks] == [s["part"] for s in spec]
        assert [k for a in m.asks for k in a.answers] == _KEYS
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


# --- the card ---------------------------------------------------------------


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_builds_five_parts_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_tan_and_double_angle

    for _, p in _all_params(40):
        card = template_tan_and_double_angle(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [1, 2, 1, 3, 4]
        assert [sp.auto_marks for sp in card.subparts] == [1, 2, 1, 0, 0]
        assert all(sp.memo_steps for sp in card.subparts)
        assert card.graph_svg and card.subparts[3].memo_svg
        last = card.subparts[4].memo_steps[-1]
        assert last.count(r"k \cdot 180^\circ") == len(p["meets"])
        if 0 in p["meets"]:
            assert r"x = k \cdot 180^\circ" in last
    assert PROBLEMS[tan_and_double_angle.id].template is template_tan_and_double_angle
