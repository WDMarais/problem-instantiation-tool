"""
Trigonometry — ``sinusoid_and_tan`` (the shared-stem P2 Q7 of 2026 May/June).

f(x) = a·sin(x − p) or a·cos(x − p) is drawn on x ∈ [−180°; 180°]; g(x) = k·tan x
is sketched by the student on the same axes, and h is g translated s° sideways.

    1  the amplitude of f                                 |a|
    2  where f′(x) ≥ 0 (or ≤ 0) on the domain             closed interval(s)
    3  sketch g on the same axes                          hand-marked
    4  g(x₀) − f(x₀) at a tan-friendly x₀                 exact, special angles
    5  how many solutions g(x) − f(x) = 0 has             counted off the sketch
    6  the asymptotes of h in the domain                  two x-values

p is a multiple of 15° but never of 90° (so f is a true shift, f′ never vanishes at
the domain's ends, and f(±180°) ≠ 0 = g(±180°)). a takes either sign, so the
amplitude is |a| and f′ ≥ 0 may be two intervals at the domain's ends. x₀ has
tan x₀ ∈ {−1, 0, 1} and x₀ − p a multiple of 30° or 45°, so 4's answer is exact
(a simple surd at worst). s is a multiple of 15° with |s| < 180°, s ≠ 0, ±90°, so h
always has exactly two asymptotes strictly inside the domain.

5 is read off a sketch, so a draw is kept only if the curves cross cleanly: every
root at least ``_MIN_GAP``° from the next and no near-touch (|g − f| dipping under
``_MIN_DIP`` without crossing). That guard lives in ``_crossings``; the F1 predicate
re-checks the count and the spacing from the printed givens.
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_PHASES = tuple(p for p in range(-165, 180, 15) if p % 90 != 0)
_AMPS = (-3, -2, -1, 1, 2, 3)
_TAN_K = (-2, -1, 1, 2)
_SHIFTS = tuple(s for s in range(-165, 180, 15) if s % 90 != 0)
_X0 = (-135, -45, 0, 45, 135)  # tan x₀ ∈ {−1, 0, 1}

_MIN_GAP = 6.0  # degrees between two roots of g − f, so a sketch can tell them apart
_MIN_DIP = 0.25  # how close g and f may come without crossing
_STEP = 0.01  # grid step for the crossings (degrees)


class IllPosedDrawError(ValueError):
    """The two curves touch, or cross too close together, to be counted off a
    sketch."""


def f_value(fn: str, a: int, p: int, x: float) -> float:
    t = math.radians(x - p)
    return a * (math.sin(t) if fn == "sin" else math.cos(t))


def _diff(fn: str, a: int, p: int, k: int, x: float) -> float:
    return k * math.tan(math.radians(x)) - f_value(fn, a, p, x)


def _bisect(fun, lo: float, hi: float) -> float:
    flo = fun(lo)
    for _ in range(60):
        mid = (lo + hi) / 2
        fm = fun(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def _crossings(fn: str, a: int, p: int, k: int) -> list[float]:
    """Every x in [−180°; 180°] with g(x) = f(x), sorted. Raises
    ``IllPosedDrawError`` on a near-touch or two roots under ``_MIN_GAP`` apart."""

    def d(x):
        return _diff(fn, a, p, k, x)

    roots: list[float] = []
    # the three tan branches, stopping just short of the asymptotes ±90°; the grid
    # is offset so it never lands on a whole degree, where exact roots sit
    for lo, hi in ((-180.0, -90.0), (-90.0, 90.0), (90.0, 180.0)):
        n = int((hi - lo) / _STEP)
        xs = [lo + 0.0037 + i * _STEP for i in range(n)]
        if lo == -180.0:
            xs[0] = -180.0
        if hi == 180.0:
            xs.append(180.0)
        vs = [d(x) for x in xs]
        for i in range(len(xs) - 1):
            if (vs[i] > 0) != (vs[i + 1] > 0):
                roots.append(_bisect(d, xs[i], xs[i + 1]))
            elif (
                0 < i
                and (vs[i - 1] > 0) == (vs[i] > 0)
                and abs(vs[i]) <= min(abs(vs[i - 1]), abs(vs[i + 1]))
            ):
                if abs(vs[i]) < _MIN_DIP:
                    raise IllPosedDrawError(f"g and f nearly touch at x ≈ {xs[i]:.1f}°")
    roots.sort()
    for r0, r1 in zip(roots, roots[1:]):
        if r1 - r0 < _MIN_GAP:
            raise IllPosedDrawError(f"roots {r0:.1f}° and {r1:.1f}° too close")
    return roots


def deriv_intervals(fn: str, a: int, p: int, rel: str) -> list[tuple[int, int]]:
    """The closed intervals of [−180°; 180°] where f′(x) ≥ 0 (``rel`` "ge") or
    ≤ 0 ("le"): between consecutive turning points of f, tested at the middle."""
    first = p + 90 if fn == "sin" else p  # a turning point; the rest are 180° apart
    turns = {t for t in range(first - 720, first + 721, 180) if -180 < t < 180}
    cuts = sorted(turns | {-180, 180})
    sign = 1 if rel == "ge" else -1

    def fprime(x):
        t = math.radians(x - p)
        return a * (math.cos(t) if fn == "sin" else -math.sin(t))

    keep = [
        (lo, hi) for lo, hi in zip(cuts, cuts[1:]) if sign * fprime((lo + hi) / 2) > 0
    ]
    merged: list[tuple[int, int]] = []
    for lo, hi in keep:
        if merged and merged[-1][1] == lo:
            merged[-1] = (merged[-1][0], hi)
        else:
            merged.append((lo, hi))
    return merged


def turning_points(fn: str, a: int, p: int) -> list[tuple[int, int]]:
    """f's turning points in the open domain, as (x, f(x)) with f(x) = ±|a|."""
    first = p + 90 if fn == "sin" else p
    xs = sorted(t for t in range(first - 720, first + 721, 180) if -180 < t < 180)
    return [(x, round(f_value(fn, a, p, x))) for x in xs]


def h_asymptotes(s: int) -> tuple[int, int]:
    """The two asymptotes of tan(x − s) in [−180°; 180°], ascending."""
    xs = [s + 90 + 180 * m for m in range(-3, 3) if -180 < s + 90 + 180 * m < 180]
    if len(xs) != 2:
        raise IllPosedDrawError(f"a shift of {s}° gives asymptotes {xs}")
    return xs[0], xs[1]


def _arg_latex(p: int) -> str:
    return rf"x - {p}^\circ" if p > 0 else rf"x + {-p}^\circ"


def _coef(c: int) -> str:
    return {1: "", -1: "-"}.get(c, str(c))


def _exact_f(fn: str, a: int, p: int, x0: int) -> sympy.Expr:
    t = sympy.pi * sympy.Rational(x0 - p, 180)
    return a * (sympy.sin(t) if fn == "sin" else sympy.cos(t))


def _gen(rng: random.Random) -> dict:
    while True:
        fn = rng.choice(("sin", "cos"))
        a, p, k = rng.choice(_AMPS), rng.choice(_PHASES), rng.choice(_TAN_K)
        try:
            roots = _crossings(fn, a, p, k)
        except IllPosedDrawError:
            continue
        x0s = [x for x in _X0 if (x - p) % 30 == 0 or (x - p) % 45 == 0]
        if x0s:
            break
    x0 = rng.choice(x0s)
    rel = rng.choice(("ge", "le"))
    s = rng.choice(_SHIFTS)

    ivs = deriv_intervals(fn, a, p, rel)
    deriv_set = sympy.Union(*(sympy.Interval(lo, hi) for lo, hi in ivs))
    g_x0 = k * sympy.tan(sympy.pi * sympy.Rational(x0, 180))
    f_x0 = _exact_f(fn, a, p, x0)
    asym = h_asymptotes(s)

    return {
        "fn": fn,
        "a": a,
        "p": p,
        "k": k,
        "x0": x0,
        "rel": rel,
        "shift": s,
        "f_latex": rf"{_coef(a)}\{fn}({_arg_latex(p)})",
        "g_latex": rf"{_coef(k)}\tan x",
        "deriv_intervals": ivs,
        "turning_points": turning_points(fn, a, p),
        "roots": [round(r, 2) for r in roots],
        "g_x0": g_x0,
        "f_x0": f_x0,
        "answer_amplitude": sympy.Integer(abs(a)),  # 1
        "answer_deriv": deriv_set,  # 2
        "answer_diff": sympy.nsimplify(g_x0 - f_x0),  # 4
        "answer_count": sympy.Integer(len(roots)),  # 5
        "answer_asym_1": sympy.Integer(asym[0]),  # 6
        "answer_asym_2": sympy.Integer(asym[1]),
    }


sinusoid_and_tan = Problem(
    id="sinusoid_and_tan",
    type_id="sinusoid_and_tan",
    name="Trig graphs — a shifted sinusoid and a tan curve on one set of axes (Q7)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_amplitude",
            "part": "amplitude",
        },
        {
            "kind": "set_solution",
            "marks_possible": 2,
            "param_key": "answer_deriv",
            "part": "deriv",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_diff",
            "part": "diff",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_count",
            "part": "count",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_asym_1",
            "part": "asymptotes",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_asym_2",
            "part": "asymptotes",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P2",
        question="7",
        marks=10,
    ),
)
