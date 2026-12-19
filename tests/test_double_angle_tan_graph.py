"""
``double_angle_tan_graph`` (2025 Nov P2 7): f = a·fn(2x) drawn on [−135°; 135°],
g = tan 2x ± 1 sketched; f's period, f shifted, the range, and where a product of
a tan factor and f has a sign on one half.

The generator's answers are never trusted: the period is 360°/2, h is checked
against f moved the printed way in floats, the range from |a|, and the zeros and
the solution set from a quarter-degree scan of the printed product (the set's
pieces rebuilt from where the sign holds, asymptotes out). Every graded mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import copy
import functools
import math
import types
from collections import defaultdict

import sympy

from content.problems import double_angle_tan_graph as module
from content.problems.double_angle_tan_graph import double_angle_tan_graph
from content.scope.double_angle_tan_graph import double_angle_tan_graph_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in double_angle_tan_graph.verifier_spec]
_X = sympy.Symbol("x")
_HALVES = {"pos": (0, 135), "neg": (-135, 0)}


def _eng():
    return Engine(
        registry=InMemoryRegistry({double_angle_tan_graph.id: double_angle_tan_graph})
    )


@functools.cache
def _all_params():
    eng = _eng()
    return [
        (s, eng.instantiate(double_angle_tan_graph.id, seed=s).params) for s in _SEEDS
    ]


def _f(p, deg):
    r = math.radians(2 * deg)
    return p["a"] * (math.cos(r) if p["fn"] == "cos" else math.sin(r))


def _scan_set(p):
    """The solution set from a quarter-degree scan: the sign at each defined
    point, then runs of holding points as intervals (an end open where the run
    stops at an asymptote)."""
    lo, hi = _HALVES[p["half"]]
    want = 1 if p["rel"] == "ge" else -1
    pts = [lo + i / 4 for i in range(4 * (hi - lo) + 1)]

    def defined(d):
        return (2 * d) % 180 != 90

    def holds(d):
        if not defined(d):
            return False
        prod = p["sigma"] * (math.tan(math.radians(2 * d)) + p["q"]) * _f(p, d)
        return want * prod >= -1e-9

    runs, cur = [], None
    for d in pts:
        if holds(d):
            cur = [d, d] if cur is None else [cur[0], d]
        elif cur is not None:
            runs.append(cur)
            cur = None
    if cur is not None:
        runs.append(cur)
    out = sympy.EmptySet
    for a, b in runs:
        # an end next to an asymptote is open; a run ending in a value stops there
        lo_open = a - 0.25 >= lo and not defined(a - 0.25) and a != lo
        hi_open = b + 0.25 <= hi and not defined(b + 0.25) and b != hi
        left = sympy.nsimplify(a - 0.25 if lo_open else a)
        right = sympy.nsimplify(b + 0.25 if hi_open else b)
        out = out.union(sympy.Interval(left, right, lo_open, hi_open))
    return out


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        assert p["answer_period"] == 360 // 2, seed
        m = abs(p["a"])
        assert p["answer_range"] == sympy.Interval(-m, m), seed
        h = sympy.sympify(p["answer_shift"])
        for deg in (5.0, 40.0, 77.0, 130.0):
            got = float(h.subs(_X, math.radians(deg)))
            assert math.isclose(got, _f(p, deg + p["shift"]), abs_tol=1e-9), seed
        lo, hi = _HALVES[p["half"]]
        zeros = [
            lo + i / 2
            for i in range(2 * (hi - lo) + 1)
            if (2 * (lo + i / 2)) % 180 != 90
            and math.isclose(math.tan(math.radians(2 * (lo + i / 2))), -p["q"])
        ]
        assert [float(z) for z in p["answer_zeros"]] == zeros, seed
        assert p["answer_sign"] == _scan_set(p), seed


def _figure(**drawn):
    blank = ProblemModel(
        "double_angle_tan_graph",
        module._givens(drawn),
        module._asks(defaultdict(lambda: None)),
    )
    return {**drawn, **replay(blank, module.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2025 Nov P2 Q7: f = cos 2x; g = tan 2x − 1; f 45° left gives −sin 2x, range
    # [−1; 1]; (1 − tan 2x)(cos 2x) ≥ 0 on [0°; 135°] is [0°; 22,5°] ∪
    # [112,5°; 135°)
    got = _figure(fn="cos", a=1, q=-1, shift=45, sigma=-1, rel="ge", half="pos")
    assert got["answer_period"] == 180
    assert sympy.simplify(got["answer_shift"] + sympy.sin(2 * _X)) == 0
    assert got["answer_range"] == sympy.Interval(-1, 1)
    assert 22.5 in [float(z) for z in got["answer_zeros"]]
    half = sympy.Rational(45, 2)
    assert got["answer_sign"] == sympy.Union(
        sympy.Interval(0, half), sympy.Interval.Ropen(5 * half, 135)
    )


def test_a_zero_of_f_inside_a_piece_stays_and_an_asymptote_is_out():
    # sin 2x is 0 at 90°: (1 − tan 2x)(sin 2x) ≥ 0 keeps it; 45° is out
    got = _figure(fn="sin", a=1, q=-1, shift=45, sigma=-1, rel="ge", half="pos")
    s = got["answer_sign"]
    assert s.contains(90) and not s.contains(45) and not s.contains(135)


def test_draws_vary_every_choice():
    ps = [p for _, p in _all_params()]
    for key in ("fn", "q", "sigma", "rel", "half"):
        assert len({p[key] for p in ps}) == 2, key
    assert {p["a"] for p in ps} == {-3, -2, -1, 1, 2, 3}
    assert {p["shift"] for p in ps} == {-90, -45, 45, 90}


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals["answer_zeros"] = set(vals["answer_zeros"])
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_marks():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(double_angle_tan_graph.id, seed=seed))
        assert r.marks_awarded == 6 == r.marks_possible, seed
    inst = eng.instantiate(double_angle_tan_graph.id, seed=2)
    p = inst.params
    # the shift the wrong way
    wrong = module.shift_wave(p["fn"], p["a"], -p["shift"])
    if sympy.simplify(wrong - p["answer_shift"]) != 0:
        assert _rate(inst, {"answer_shift": wrong}).marks_awarded == 5
    # the asymptote kept in
    lo, hi = _HALVES[p["half"]]
    closed = p["answer_sign"].union(
        sympy.FiniteSet(*[x for x in (45, 135, -45, -135) if lo <= x <= hi])
    )
    assert _rate(inst, {"answer_sign": closed}).marks_awarded == 4


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_graded_ask_answers_its_parts_keys():
    by_part: dict[str, list[str]] = {}
    for s in double_angle_tan_graph.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in _all_params()[:20]:
        graded = [a for a in module.model(p).asks if a.answers]
        assert [a.key for a in graded] == list(by_part), seed
        for a in graded:
            assert list(a.answers) == by_part[a.key], (seed, a.key)


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = double_angle_tan_graph_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], seed


def _drawn(seed=2, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_rejects_a_set_with_an_asymptote_in():
    p = _drawn().params
    lo, hi = _HALVES[p["half"]]
    bad = p["answer_sign"].union(
        sympy.FiniteSet(*[x for x in (45, 135, -45, -135) if lo <= x <= hi])
    )
    reasons = double_angle_tan_graph_in_scope(_drawn(answer_sign=bad))
    assert any("in the set is wrong" in why for why in reasons), reasons


def test_predicate_rejects_a_phase_left_in_h():
    # cos(2x + 60°) is no single ratio of 2x: a phase is left
    unreduced = sympy.cos(2 * _X + sympy.pi / 3)
    reasons = double_angle_tan_graph_in_scope(_drawn(answer_shift=unreduced))
    assert any("not one ratio of 2x" in why for why in reasons), reasons


def test_predicate_rejects_a_wrong_range():
    reasons = double_angle_tan_graph_in_scope(_drawn(answer_range=sympy.Interval(0, 2)))
    assert any("the range is" in why for why in reasons), reasons


def test_predicate_rejects_a_missing_zero():
    p = _drawn(seed=2).params
    reasons = double_angle_tan_graph_in_scope(
        _drawn(answer_zeros=p["answer_zeros"][:-1])
    )
    assert any("the zeros are" in why for why in reasons), reasons


def test_template_builds_five_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_double_angle_tan_graph

    for detail in ("full", "short"):
        for _, p in _all_params()[:20]:
            card = template_double_angle_tan_graph(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [1, 3, 1, 1, 4]
            assert all(sp.memo_steps for sp in card.subparts)
            assert card.graph_svg
            assert card.subparts[1].memo_svg
    assert PROBLEMS[double_angle_tan_graph.id].template is (
        template_double_angle_tan_graph
    )
