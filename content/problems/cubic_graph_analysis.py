"""
Calculus — ``cubic_graph_analysis`` (the shared-stem compound, NSC P1 cubic read
off its graph).

One drawn cubic ``f`` with its two turning points labelled, and a run of parts
that read f′ and f″ from the picture rather than from an equation. The tagged
papers (2020 Nov, 2021 May and Nov, 2022 May, 2023 May and Nov, 2024 Nov, 2025
Nov, 2026 May) set these as the closing parts of the cubic question:

    derivative_roots  where f′(x) = 0: the turning points' x, read back       (2)
    f_prime_sign      where f′(x) < 0 (or > 0): f decreasing (increasing)    (2)
    inflection        the x-coordinate of the point of inflection            (2)
    concavity         where f is concave up (or down)                        (2)
    k_three_roots     k for which f(x) = k (or f(x) + k = 0) has three roots (2)
    shifted           where g(x) = f(x − h) is increasing                    (2)
    product_sign      where f′(x) · f″(x) < 0                                (3)

and one paper-only part, picked by a paper and never shown on the worksheet:

    stationary_x      derivative_roots marked as one, both x or nothing      (1)

The equation is not printed: every part follows from the turning points and the
leading coefficient's sign, which is the skill these parts test. Deriving the
turning points from an equation is ``cubic_shared_analysis``'s.

The shape: ``f′(x) = 3a(x − t₁)(x − t₂)`` with t₁ + t₂ even, so the point of
inflection ``x = (t₁ + t₂)/2`` is whole and so is every coefficient of f. Eight
marks are engine-graded; the paper layer splits each part's headline marks into
those and hand-marked method lines.

**F1-gated** (``cubic_graph_analysis_in_scope``): from the presented f, f′ has two
distinct integer roots with an even sum, the coefficients are integers, and both
turning points stay on a printable scale.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")
_oo = sympy.oo

_A_CHOICES = (-2, -1, -1, 1, 1, 2)  # a = ±1 twice as often as ±2
_T = range(-4, 5)  # the turning points' x
_D = range(-12, 13)  # the y-intercept
_SHIFTS = (-3, -2, -1, 1, 2, 3)
LIMIT = 40  # |a turning point's y| at most this: a graph that prints legibly


def _open(lo, hi) -> sympy.Set:
    return sympy.Interval.open(lo, hi)


def analyse(a: int, t1: int, t2: int, d: int) -> dict | None:
    """Every mode-free answer, re-derived from (a, t₁, t₂, d); None when out of
    scope. Shared by the generator and the F1 predicate so they agree by
    construction."""
    if a == 0 or t1 >= t2 or (t1 + t2) % 2:
        return None
    f = sympy.expand(sympy.integrate(3 * a * (_x - t1) * (_x - t2), _x) + d)
    y1, y2 = int(f.subs(_x, t1)), int(f.subs(_x, t2))
    if max(abs(y1), abs(y2)) > LIMIT:
        return None
    p = (t1 + t2) // 2
    lo_y, hi_y = sorted((y1, y2))
    between, outside = _open(t1, t2), _open(-_oo, t1) | _open(t2, _oo)
    left, right = _open(-_oo, p), _open(p, _oo)
    return {
        "f_expanded": f,
        "y1": y1,
        "y2": y2,
        "p": p,
        "derivative_roots": frozenset((t1, t2)),
        "decreasing_set": between if a > 0 else outside,
        "increasing_set": outside if a > 0 else between,
        "concave_up_set": right if a > 0 else left,
        "concave_down_set": left if a > 0 else right,
        "y_min": lo_y,
        "y_max": hi_y,
    }


def _gen(rng: random.Random) -> dict:
    while True:
        a = rng.choice(_A_CHOICES)
        t1, t2 = sorted(rng.sample(_T, 2))
        d = rng.choice(_D)
        res = analyse(a, t1, t2, d)
        if res is not None:
            break
    sign_ask = rng.choice(("<", ">"))  # f′(x) < 0 or > 0
    concave_ask = rng.choice(("up", "down"))
    k_form = rng.choice(("equals", "plus"))  # f(x) = k, or f(x) + k = 0
    h = rng.choice(_SHIFTS)
    lo_y, hi_y = res["y_min"], res["y_max"]
    f = res["f_expanded"]
    f1, f2 = sympy.diff(f, _x), sympy.diff(f, _x, 2)
    return {
        "a": a,
        "t1": t1,
        "t2": t2,
        "d": d,
        **res,
        "sign_ask": sign_ask,
        "concave_ask": concave_ask,
        "k_form": k_form,
        "h": h,
        "f_prime_set": res["decreasing_set" if sign_ask == "<" else "increasing_set"],
        "inflection_x": res["p"],
        "concave_set": res[f"concave_{concave_ask}_set"],
        "k_set": _open(lo_y, hi_y) if k_form == "equals" else _open(-hi_y, -lo_y),
        # g(x) = f(x − h) is f moved h to the right: its increasing set moves too
        "shifted_set": sympy.solveset(f1.subs(_x, _x - h) > 0, _x, sympy.S.Reals),
        "product_set": sympy.solveset(f1 * f2 < 0, _x, sympy.S.Reals),
    }


def _step(kind: str, key: str, part: str, marks: int = 1) -> dict:
    return {"kind": kind, "marks_possible": marks, "param_key": key, "part": part}


cubic_graph_analysis = Problem(
    id="cubic_graph_analysis",
    type_id="cubic_graph_analysis",
    name="A cubic read off its graph: f′ and f″ from the turning points (NSC P1)",
    artifact_type="practice",
    problem_spec=_gen,
    # Eight answer-value marks, nine with the paper-only part; the paper layer
    # splits each part's headline marks into these and hand-marked method lines.
    verifier_spec=[
        _step("set_equality", "derivative_roots", "derivative_roots", marks=2),
        _step("set_solution", "f_prime_set", "f_prime_sign"),
        _step("symbolic_equality", "inflection_x", "inflection"),
        _step("set_solution", "concave_set", "concavity"),
        _step("set_solution", "k_set", "k_three_roots"),
        _step("set_solution", "shifted_set", "shifted"),
        _step("set_solution", "product_set", "product_sign"),
        # 2026 May/June 7.3.1 gives the two x one mark: the same answer, all or none
        _step("set_equality", "derivative_roots", "stationary_x"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2024 Nov P1",
        question="9",  # the drawn cubic's closing parts
        marks=8,
    ),
)
