"""
``parallel_lines_ratio_area`` (2025 November P2 11.1): △ABC, E on BA produced, D
and F on BC with AD ∥ EF, G where EF cuts AC; CF/FB = p/q and CG/GA = m/n printed.
FD/CF and BA/EA by the prop theorem, then △GCF : GFDA.

The generator's answers are never trusted: they are recomputed two ways from the
printed ratios, by the theorems (in units of CF = p, FB = q) and by coordinates (a
triangle of an arbitrary shape built here, D placed by AD ∥ GF, E where FG meets BA,
lengths and shoelace areas measured). Every engine mark is round-tripped through
the verifier, and the F1 predicate is exercised both ways. Numbers only.
"""

import copy
import functools
import math
import types
from fractions import Fraction

import pytest
import sympy

from content.problems.parallel_lines_ratio_area import parallel_lines_ratio_area
from content.scope.parallel_lines_ratio_area import parallel_lines_ratio_area_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_ID = parallel_lines_ratio_area.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: parallel_lines_ratio_area}))


@functools.cache
def _all_params():
    eng = _eng()
    return [(s, eng.instantiate(_ID, seed=s).params) for s in _SEEDS]


def _by_theorems(m, n, p, q):
    cf, fb = Fraction(p), Fraction(q)
    fd = cf * Fraction(n, m)  # FD/CF = GA/CG, prop theorem in △CAD
    bd = fb - fd
    ba_ea = bd / fd  # BA/EA = BD/DF, prop theorem in △BEF
    # CG : CA = CF : CD = m : (m + n); ½ab sin C cancels the sine
    small = Fraction(m * m)
    big = Fraction((m + n) * (m + n))
    return fd / cf, ba_ea, small / (big - small)


def _area(*pts):
    s = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2


def _by_coordinates(m, n, p, q, b=(3.0, 0.4), c=(1.1, -2.3)):
    """The three answers measured on a triangle A = origin, B and C as given."""
    a = (0.0, 0.0)

    def at(t, x, y):
        return (x[0] + t * (y[0] - x[0]), x[1] + t * (y[1] - x[1]))

    f = at(p / (p + q), c, b)
    g = at(m / (m + n), c, a)
    # D on CB with AD ∥ GF: A + s(F − G) meets C + t(B − C)
    u, v = (f[0] - g[0], f[1] - g[1]), (b[0] - c[0], b[1] - c[1])
    det = u[0] * -v[1] - u[1] * -v[0]
    s = ((c[0] - a[0]) * -v[1] - (c[1] - a[1]) * -v[0]) / det
    d = (a[0] + s * u[0], a[1] + s * u[1])
    # E on line BA with E − F ∥ G − F
    w = (a[0] - b[0], a[1] - b[1])
    det = w[0] * -u[1] - w[1] * -u[0]
    k = ((f[0] - b[0]) * -u[1] - (f[1] - b[1]) * -u[0]) / det
    e = (b[0] + k * w[0], b[1] + k * w[1])
    return (
        math.dist(f, d) / math.dist(c, f),
        math.dist(b, a) / math.dist(e, a),
        _area(g, c, f) / _area(g, f, d, a),
    )


def test_every_answer_matches_both_independent_solves():
    for seed, p in _all_params():
        want = _by_theorems(p["m"], p["n"], p["p"], p["q"])
        got = (p["answer_ratio"], p["answer_produced"], p["answer_area"])
        assert tuple(sympy.Rational(x.numerator, x.denominator) for x in want) == got
        measured = _by_coordinates(p["m"], p["n"], p["p"], p["q"])
        for x, y in zip(want, measured):
            assert math.isclose(float(x), y, rel_tol=1e-9), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P2 Q11.1: CF/FB = 2/5, CG/GA = 3/2; 2/3, 11/4, 9/16
    want = (Fraction(2, 3), Fraction(11, 4), Fraction(9, 16))
    assert _by_theorems(3, 2, 2, 5) == want
    for x, y in zip(want, _by_coordinates(3, 2, 2, 5)):
        assert math.isclose(float(x), y, rel_tol=1e-9)


def test_draws_vary_every_choice():
    ps = [p for _, p in _all_params()]
    assert len({(p["m"], p["n"], p["p"], p["q"]) for p in ps}) > 50
    assert len({p["answer_produced"] for p in ps}) > 12
    assert len({p["answer_area"] for p in ps}) > 12
    assert len({p["labels"]["A"] for p in ps}) == 5
    assert {p["pose"]["reflect"] for p in ps} == {True, False}


# --- the verifier -----------------------------------------------------------


def _rate(inst, ratio=None, produced=None, area=None, reason="prop theorem"):
    p = inst.params
    steps = [
        SubmittedStep(
            {
                "value": str(p["answer_ratio"] if ratio is None else ratio),
                "reason": reason,
            }
        ),
        SubmittedStep(
            {
                "value": str(p["answer_produced"] if produced is None else produced),
                "reason": reason,
            }
        ),
        SubmittedStep(str(p["answer_area"] if area is None else area)),
    ]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_the_memo_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(_ID, seed=seed))
        assert r.marks_awarded == 5 == r.marks_possible, seed
    inst = eng.instantiate(_ID, seed=3)
    for other in ("line ∥ one side of △", "proportionality theorem"):
        assert _rate(inst, reason=other).marks_awarded == 5, other
    # real theorems, but not these steps'
    for wrong in ("midpoint theorem", "converse prop theorem", "similar triangles"):
        assert _rate(inst, reason=wrong).marks_awarded == 3, wrong
    p = inst.params
    assert _rate(inst, ratio=1 / p["answer_ratio"]).marks_awarded == 4
    assert _rate(inst, produced=p["answer_produced"] + 1).marks_awarded == 4
    # △GCF : △CDA in place of the quadrilateral
    m, n = p["m"], p["n"]
    assert _rate(inst, area=sympy.Rational(m * m, (m + n) ** 2)).marks_awarded == 4


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = parallel_lines_ratio_area_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], (seed, reasons)


def _why(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    pts = changes.pop("pts", None)
    if pts:
        p["pts"].update(pts)
    p.update(changes)
    return parallel_lines_ratio_area_in_scope(types.SimpleNamespace(params=p))


def _drawn(m, n, p, q, angle_a=60.0, ac=0.6):
    """A full set of params for the ratios, the points built here, for the room
    rejections."""
    a, b = (0.0, 0.0), (1.0, 0.0)
    c = (ac * math.cos(math.radians(-angle_a)), ac * math.sin(math.radians(-angle_a)))
    want = [float(x) for x in _by_theorems(m, n, p, q)]
    # _by_coordinates builds the same figure; reuse its construction
    f = (c[0] + p / (p + q) * (b[0] - c[0]), c[1] + p / (p + q) * (b[1] - c[1]))
    t = p * (m + n) / (m * (p + q))
    d = (c[0] + t * (b[0] - c[0]), c[1] + t * (b[1] - c[1]))
    g = (c[0] * n / (m + n), c[1] * n / (m + n))
    e = (-1 / want[1], 0.0)
    return {
        "m": m,
        "n": n,
        "p": p,
        "q": q,
        "pts": {"A": a, "B": b, "C": c, "D": d, "E": e, "F": f, "G": g},
        "answer_ratio": want[0],
        "answer_produced": want[1],
        "answer_area": want[2],
    }


@pytest.mark.parametrize(
    "change, match",
    [
        ({"m": 1.5}, "positive wholes"),
        ({"labels": dict(zip("ABCDEFG", "ABCDEFO"))}, "seven distinct"),
        ({"labels": dict(zip("ABCDEFG", "ABCDEFA"))}, "seven distinct"),
        ({"pts": {"C": (0.5, 0.0)}}, "in line"),
        ({"pts": {"E": (0.3, 0.0)}}, "BA produced"),
        ({"pts": {"G": (0.0, -0.1)}}, "inside AC"),
        (_drawn(4, 2, 2, 6), "lowest terms"),
        (_drawn(1, 1, 1, 2), "no label room"),  # BA/EA = 1, AE = AB
        (_drawn(2, 1, 1, 5), "no label room"),  # FD under 0,12 of CB
        (_drawn(5, 1, 1, 5), "no label room"),  # GA a sixth of CA
    ],
)
def test_predicate_rejects_an_ill_posed_figure(change, match):
    reasons = _why(**change)
    assert any(match in why for why in reasons), reasons


def test_the_room_rejections_are_otherwise_well_formed():
    for args in ((1, 1, 1, 2), (2, 1, 1, 5), (5, 1, 1, 5)):
        reasons = _why(**_drawn(*args))
        assert reasons == ["the drawn figure leaves no label room on BC, AC or AE"]


def test_predicate_rejects_numbers_the_drawing_does_not_have():
    p = dict(_all_params())[3]
    assert any("answer_area" in w for w in _why(answer_area=p["answer_area"] + 1))
    assert any("CF/FB" in w for w in _why(p=p["p"] + p["q"], q=1))
    assert any("CG/GA" in w for w in _why(m=p["m"] + p["n"], n=1))
    d = p["pts"]["D"]
    assert any("parallel" in w for w in _why(pts={"D": (d[0] + 0.02, d[1])}))


def test_template_builds_three_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.euclidean_geometry import (
        template_parallel_lines_ratio_area,
    )

    for detail in ("full", "short"):
        for _, p in _all_params()[:20]:
            card = template_parallel_lines_ratio_area(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [2, 4, 4]
            assert all(sp.memo_steps for sp in card.subparts)
            assert card.graph_svg
    assert PROBLEMS[_ID].template is template_parallel_lines_ratio_area
