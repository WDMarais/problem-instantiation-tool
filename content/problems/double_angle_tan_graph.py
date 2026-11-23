"""
Trigonometry — ``double_angle_tan_graph`` (2025 Nov P2 Q7, 10 marks).

f(x) = a·fn(2x), fn cos or sin, is drawn on x ∈ [−135°; 135°]; g(x) = tan 2x + q
is to be sketched on the same axes.

    1   the period of f                                   360°/2 = 180°
    2   draw g (hand-marked)                              asymptotes 45° + k·90°,
                                                          the x-intercepts, (0; q)
    3   f moved s° left or right to h, simplest form      a·fn(2x ± 2s°), one ±sin
                                                          or ±cos of 2x
    4   the range of h                                    [−|a|; |a|]
    5   where σ(tan 2x + q)·f(x) ≥ 0 (or ≤ 0) on one      the zeros of the factor,
        half of the domain                                then the pieces by sign

**The method.** The period of fn(bx) is 360°/b. The shift: f(x ± s) and the
reduction (2·45° = 90°, 2·90° = 180°) leave one ratio. The range of a·fn is
[−|a|; |a|], a shift does not change it. For 5: tan 2x = −q gives the factor's
zeros in the half; with σ = −1 the factor is −g, so the inequality turns round
(the source's (1 − tan 2x)(cos 2x) ≥ 0 is (tan 2x − 1)(cos 2x) ≤ 0); then read
off where g and f have the same or opposite signs. The asymptotes of g are left
out; a zero of either factor is in (the inequality is not strict).

**The draw.** fn and the sign of a, |a| from 1 to 3, q = ±1 (tan 2x = ∓1, so the
x-intercepts are at 22,5° + k·45° steps, as in the source), the shift 45° or
90° either way, σ, ≥ or ≤, and the half [0°; 135°] or [−135°; 0°]. A zero of
f that falls on an asymptote of g (cos 2x at ±45°, ±135°) is undefined, so it is
out. Every draw is well-posed.

Engine-graded: the period, h, the range, the factor's zeros (a set) and the
solution set (2 marks, by ``set_solution``). The sketch and the sign rewrite are
hand-marked: 6 of 10 auto.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict

import sympy

from content.steps import trig_graphs as tg
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

X = sympy.Symbol("x")
FREQ = 2  # f and g are both of 2x
DOMAIN = (-135, 135)
HALVES = {"pos": (0, 135), "neg": (-135, 0)}


def _deg(x) -> sympy.Expr:
    return sympy.pi * sympy.Rational(x) / 180


def _fn(fn: str):
    return sympy.cos if fn == "cos" else sympy.sin


def shift_wave(fn: str, a: int, s: int) -> sympy.Expr:
    """a·fn(2x) moved s° left (s < 0: right): a·fn(2(x + s°)), which sympy
    reduces to one ±sin or ±cos of 2x for s a multiple of 45°."""
    return sympy.expand(a * _fn(fn)(FREQ * X + FREQ * _deg(s)))


def tan_zeros(q: int, lo: int, hi: int) -> list[sympy.Rational]:
    """Every x in [lo; hi] with tan 2x + q = 0, ascending."""
    base = sympy.atan(-q) * 180 / sympy.pi  # 2x = base + k·180°
    out = []
    for k in range(-4, 5):
        x = sympy.Rational(base + 180 * k) / 2
        if lo <= x <= hi:
            out.append(x)
    return sorted(out)


def _asymptotes(lo: int, hi: int) -> list[sympy.Rational]:
    """Where tan 2x is undefined in [lo; hi]: x = 45° + k·90°."""
    return [
        sympy.Rational(45 + 90 * k) for k in range(-3, 3) if lo <= 45 + 90 * k <= hi
    ]


def _f_zeros(fn: str, lo: int, hi: int) -> list[sympy.Rational]:
    """Where fn(2x) = 0 in [lo; hi]: k·90° for sin, 45° + k·90° for cos."""
    start = 45 if fn == "cos" else 0
    return [
        sympy.Rational(start + 90 * k)
        for k in range(-3, 3)
        if lo <= start + 90 * k <= hi
    ]


def product_value(fn: str, a: int, q: int, sigma: int, x: float) -> float:
    """σ·(tan 2x + q)·a·fn(2x) at x, in floats."""
    r = math.radians(FREQ * x)
    f = a * (math.cos(r) if fn == "cos" else math.sin(r))
    return sigma * (math.tan(r) + q) * f


def tan_product_sign(
    fn: str, a: int, q: int, sigma: int, rel: str, lo: int, hi: int
) -> tuple[list, sympy.Set]:
    """Where σ·(tan 2x + q)·a·fn(2x) ≥ 0 (``rel`` "ge") or ≤ 0 ("le") on
    [lo; hi]: (the cuts, the set). The cuts are the window's ends, the zeros of
    both factors and the asymptotes; each open piece takes its middle's sign, a
    zero is in, an asymptote is out, and a window end that is neither goes with
    its piece."""
    asym = set(_asymptotes(lo, hi))
    zeros = (set(_f_zeros(fn, lo, hi)) | set(tan_zeros(q, lo, hi))) - asym
    cuts = sorted({sympy.Integer(lo), sympy.Integer(hi)} | asym | zeros)
    want = 1 if rel == "ge" else -1
    pieces = []
    for left, right in zip(cuts, cuts[1:]):
        mid = float(left + right) / 2
        if want * product_value(fn, a, q, sigma, mid) > 0:
            lo_in = left in zeros or (left == lo and left not in asym)
            hi_in = right in zeros or (right == hi and right not in asym)
            pieces.append(sympy.Interval(left, right, not lo_in, not hi_in))
    pieces += [sympy.FiniteSet(z) for z in zeros]
    return cuts, sympy.Union(*pieces)


OPS = {
    **tg.OPS,
    "shift_wave": lambda fn, a, s: (shift_wave(fn, a, s),),
    "tan_zeros": lambda q, lo, hi: (tan_zeros(q, lo, hi),),
    "tan_product_sign": lambda fn, a, q, sigma, rel, lo, hi: tan_product_sign(
        fn, a, q, sigma, rel, lo, hi
    ),
}


def _asks(r) -> tuple[Ask, ...]:
    return (
        Ask(
            "period",
            (Move("period", {"n": FREQ}, {"answer_period": r["answer_period"]}),),
            answers=("answer_period",),
        ),
        Ask(
            "shift",
            (
                Move(
                    "shift_wave",
                    {"fn": "fn", "a": "a", "s": "shift"},
                    {"answer_shift": r["answer_shift"]},
                ),
            ),
            answers=("answer_shift",),
        ),
        Ask(
            "range",
            (
                Move(
                    "range_bounds",
                    {"a": "a", "q": 0},
                    {"range_lo": r["range_lo"], "range_hi": r["range_hi"]},
                ),
                Move(
                    "closed_interval",
                    {"lo": "range_lo", "hi": "range_hi"},
                    {"answer_range": r["answer_range"]},
                ),
            ),
            answers=("answer_range",),
        ),
        Ask(
            "sign",
            (
                Move(
                    "tan_zeros",
                    {"q": "q", "lo": "lo", "hi": "hi"},
                    {"answer_zeros": r["answer_zeros"]},
                ),
                Move(
                    "tan_product_sign",
                    {
                        "fn": "fn",
                        "a": "a",
                        "q": "q",
                        "sigma": "sigma",
                        "rel": "rel",
                        "lo": "lo",
                        "hi": "hi",
                    },
                    {"cuts": r["cuts"], "answer_sign": r["answer_sign"]},
                ),
            ),
            answers=("answer_zeros", "answer_sign"),
        ),
    )


def _givens(p: dict) -> dict:
    lo, hi = HALVES[p["half"]]
    return {
        "fn": p["fn"],
        "a": p["a"],
        "q": p["q"],
        "shift": p["shift"],
        "sigma": p["sigma"],
        "rel": p["rel"],
        "lo": lo,
        "hi": hi,
    }


def model(params: dict) -> ProblemModel:
    """f = a·fn(2x) and g = tan 2x + q on [−135°; 135°]: f's period, f shifted,
    the shift's range, and where σ·g·f has a sign on one half."""
    return ProblemModel(
        problem_id="double_angle_tan_graph",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    drawn = {
        "fn": rng.choice(("cos", "sin")),
        "a": rng.choice((1, 2, 3)) * rng.choice((1, -1)),
        "q": rng.choice((1, -1)),
        "shift": rng.choice((45, 90)) * rng.choice((1, -1)),  # > 0: to the left
        "sigma": rng.choice((1, -1)),
        "rel": rng.choice(("ge", "le")),
        "half": rng.choice(tuple(HALVES)),
    }
    blank = ProblemModel(
        "double_angle_tan_graph", _givens(drawn), _asks(defaultdict(lambda: None))
    )
    return {**drawn, **replay(blank, OPS)}


def _step(kind: str, marks: int, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": marks, "param_key": key, "part": part}


double_angle_tan_graph = Problem(
    id="double_angle_tan_graph",
    type_id="trig_graph_analysis",
    name="cos 2x drawn, tan 2x + q sketched: period, a shift, a range, a "
    "product's sign",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("numeric_equality", 1, "answer_period", "period"),
        _step("symbolic_equality", 1, "answer_shift", "shift"),
        _step("set_solution", 1, "answer_range", "range"),
        _step("set_equality", 1, "answer_zeros", "sign"),
        _step("set_solution", 2, "answer_sign", "sign"),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="7", marks=10),
)
