"""
Trigonometry — ``sinusoid_and_tan`` (the shared-stem 2026 May/June P2 Q7: f a
shifted sin or cos drawn, g = k·tan x sketched on the same axes, then values, a
solution count and a shifted tan's asymptotes).

The generator's answers are never trusted: where f′ ≥ 0 is solved with SymPy, the
crossings are counted by a separate scan in radians, g − f at x₀ is evaluated
exactly, and h's asymptotes come from solving cos(x − s) = 0. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
"""

import math
import types

import sympy

from content.problems.sinusoid_and_tan import sinusoid_and_tan
from content.scope.sinusoid_and_tan import sinusoid_and_tan_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = [
    "answer_amplitude",
    "answer_deriv",
    "answer_diff",
    "answer_count",
    "answer_asym_1",
    "answer_asym_2",
]
_SEEDS = range(150)
x = sympy.Symbol("x", real=True)
_DOMAIN = sympy.Interval(-180, 180)


def _eng():
    return Engine(registry=InMemoryRegistry({sinusoid_and_tan.id: sinusoid_and_tan}))


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    ).marks_awarded


def _deg(e):
    return sympy.pi * e / 180


def _count_crossings(fn, a, p, k):
    """Sign changes of k·tan t − f(t), t in radians, branch by branch."""
    wave = math.sin if fn == "sin" else math.cos
    n = 0
    for lo, hi in ((-math.pi, -math.pi / 2), (-math.pi / 2, math.pi / 2)):
        n += _branch(lambda t: k * math.tan(t) - a * wave(t - math.radians(p)), lo, hi)
    n += _branch(
        lambda t: k * math.tan(t) - a * wave(t - math.radians(p)),
        math.pi / 2,
        math.pi,
    )
    return n


def _branch(d, lo, hi, step=0.0004):
    xs = [lo + 1e-6 + i * step for i in range(int((hi - lo) / step))]
    vs = [d(t) for t in xs]
    return sum((u > 0) != (w > 0) for u, w in zip(vs, vs[1:]))


def _solve(fn, a, p, k, x0, rel, s):
    """Everything the parts ask, from the givens alone."""
    trig = sympy.sin if fn == "sin" else sympy.cos
    f = a * trig(_deg(x - p))
    fp = sympy.diff(f, x)
    # solveset gets the periodic inequality wrong (2sin(x − 45°): [0°; 135°]), so
    # take f′'s zeros from it and test the sign between them
    zeros = sorted(sympy.solveset(fp, x, _DOMAIN))
    cuts = [-180, *(z for z in zeros if -180 < z < 180), 180]
    sign = 1 if rel == "ge" else -1
    deriv = sympy.Union(
        *(
            sympy.Interval(lo, hi)
            for lo, hi in zip(cuts, cuts[1:])
            if sign * fp.subs(x, (lo + hi) / 2) > 0
        )
    )
    diff = sympy.nsimplify(k * sympy.tan(_deg(x0)) - f.subs(x, x0))
    asym = sorted(sympy.solveset(sympy.cos(_deg(x - s)), x, _DOMAIN))
    return abs(a), deriv, diff, _count_crossings(fn, a, p, k), asym


def _givens(p):
    return p["fn"], p["a"], p["p"], p["k"], p["x0"], p["rel"], p["shift"]


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(sinusoid_and_tan.id, seed=seed).params
        amp, deriv, diff, count, asym = _solve(*_givens(p))
        assert p["answer_amplitude"] == amp, seed
        assert p["answer_deriv"] == deriv, seed
        assert sympy.simplify(p["answer_diff"] - diff) == 0, seed
        assert p["answer_count"] == count, seed
        assert [p["answer_asym_1"], p["answer_asym_2"]] == asym, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q7: f = 2 sin(x − 45°), g = −tan x, x₀ = −45°, h = g moved
    # 45° right: amplitude 2, f′ ≥ 0 on [−45°; 135°], 3, 2 solutions, x = −45°
    # and x = 135° (numbers only)
    amp, deriv, diff, count, asym = _solve("sin", 2, 45, -1, -45, "ge", 45)
    assert amp == 2 and deriv == sympy.Interval(-45, 135)
    assert diff == 3 and count == 2 and asym == [-45, 135]


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(sinusoid_and_tan.id, seed=s).params for s in _SEEDS]
    assert {p["fn"] for p in ps} == {"sin", "cos"}
    assert {p["a"] > 0 for p in ps} == {True, False}
    assert {p["shift"] > 0 for p in ps} == {True, False}
    assert {p["rel"] for p in ps} == {"ge", "le"}
    assert {len(p["deriv_intervals"]) for p in ps} == {1, 2}
    assert {int(p["answer_count"]) for p in ps} >= {2, 4}
    assert any(not p["answer_diff"].is_rational for p in ps)
    assert len({p["answer_deriv"] for p in ps}) > 15


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        assert _rate(eng.instantiate(sinusoid_and_tan.id, seed=seed)) == 7
    inst = eng.instantiate(sinusoid_and_tan.id, seed=3)
    p = inst.params
    assert _rate(inst, {"answer_amplitude": -p["answer_amplitude"]}) == 6
    assert _rate(inst, {"answer_count": p["answer_count"] + 1}) == 6
    assert _rate(inst, {"answer_asym_1": p["answer_asym_1"] + 180}) == 6
    lo, hi = p["deriv_intervals"][0]
    wrong = sympy.Interval(lo - 15, hi)
    assert _rate(inst, {"answer_deriv": wrong}) == 5
    assert _rate(inst, {"answer_diff": float(p["answer_diff"]) + 0.001}) == 7


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(sinusoid_and_tan.id, seed=seed)
        assert sinusoid_and_tan_in_scope(inst) == [], seed


def _source(**changes):
    p = {
        "fn": "sin",
        "a": 2,
        "p": 45,
        "k": -1,
        "x0": -45,
        "shift": 45,
        "answer_count": 2,
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_figure():
    assert sinusoid_and_tan_in_scope(_source()) == []


def test_predicate_rejects_an_unshifted_f():
    reasons = sinusoid_and_tan_in_scope(_source(p=90))
    assert any("unshifted" in why for why in reasons)


def test_predicate_rejects_a_non_special_x0():
    reasons = sinusoid_and_tan_in_scope(_source(x0=60))
    assert any("tan 60°" in why for why in reasons)


def test_predicate_rejects_a_shift_onto_the_domain_ends():
    reasons = sinusoid_and_tan_in_scope(_source(shift=90))
    assert any("not two" in why for why in reasons)


def test_predicate_rejects_a_wrong_count():
    reasons = sinusoid_and_tan_in_scope(_source(answer_count=4))
    assert any("2 solutions" in why for why in reasons)


# --- template + registration ------------------------------------------------


def test_template_builds_six_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_sinusoid_and_tan

    for seed in range(20):
        p = _eng().instantiate(sinusoid_and_tan.id, seed=seed).params
        for detail in ("full", "short"):
            card = template_sinusoid_and_tan(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [1, 2, 3, 1, 1, 2]
            assert [sp.auto_marks for sp in card.subparts] == [1, 2, 0, 1, 1, 2]
            # the stem draws f alone; g (and its asymptotes) only in 3's memo
            assert card.graph_svg.count("<polyline") < card.subparts[2].memo_svg.count(
                "<polyline"
            )
            assert "stroke-dasharray" not in card.graph_svg
    assert PROBLEMS[sinusoid_and_tan.id].template is template_sinusoid_and_tan


def test_the_paper_slot_takes_the_whole_question():
    from worksheets.paper import PAPERS, build_paper, question_of

    rendered = build_paper(PAPERS["2026_mj_p2"], seed=4)
    rows = [rs for rs in rendered if question_of(rs.slot.number) == "7"]
    assert [rs.slot.number for rs in rows] == [
        "7",
        "7.1",
        "7.2",
        "7.3",
        "7.4",
        "7.5",
        "7.6",
    ]
    assert sum(rs.slot.marks for rs in rows) == 10
    assert not any(rs.warnings or rs.mark_warning for rs in rows)
