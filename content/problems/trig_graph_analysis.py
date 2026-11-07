"""
Trigonometry — ``trig_graph_analysis`` (the shared-stem P2 Q7).

Two curves on x ∈ [−180°, 180°]:  f(x) = a·cos x + q  and  g(x) = sin(bx).  Six
properties are read straight off the equations (no drawing, so the whole question is
engine-graded):

    7.1  range of f                                     [q − |a| ; q + |a|]
    7.2  period of g                                    360°/b
    7.3  where f is increasing                          f′ = −a sin x > 0
    7.4.1  where g·f′ < 0                                a·sin(bx)·sin x > 0
    7.4.2  where f ≤ 0                                   cos x ≤ −q/a  (≥ when a < 0)
    7.5  g shifted s° right → h, in simplest form       sin(b(x − s°))

f is pinned so the 7.4.2 boundary −q/a is a nice cosine value (−½, 0, ½ ⇒ 120°, 90°,
60°); a takes either sign, so f may be a cosine reflected in the x-axis, which moves
7.3 to the other half of the domain and turns 7.4.2 into one middle interval.
b ∈ {1, 2, 3} and the right-shift s is a multiple of 90°/b, so h collapses to a single
±sin/±cos. The two sign intervals (7.3, 7.4.1) are found from where their product's
factors change sign, not from a case table. Every part is well-posed for every draw
(a ≠ 0, a real cosine level, a clean shift), so no F1 scope predicate. The four
interval answers are graded with ``set_solution`` (mutual subset), the period with
``numeric_equality`` and the shifted equation with ``symbolic_equality``; all 10
marks are engine-graded.
"""

from __future__ import annotations

import random

import sympy

from content.steps import trig_graphs as tg
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (|a|, q) with −q/a ∈ {−½, 0, ½} for either sign of a, so f ≤ 0 has a nice
# boundary angle
_FQ = ((2, 1), (4, 2), (2, -1), (4, -2), (2, 0), (3, 0), (4, 0))
_B = (1, 2, 3)
# right-shift options per b: multiples of 90°/b, so sin(b(x − s°)) is a single ±sin/±cos
_SHIFT = {1: (90, 180, 270), 2: (45, 90, 135), 3: (30, 60, 90)}


def _f_latex(a: int, q: int) -> str:
    coeff = {1: "", -1: "-"}.get(a, str(a))
    body = rf"{coeff}\cos x"
    if q > 0:
        body += rf" + {q}"
    elif q < 0:
        body += rf" - {abs(q)}"
    return body


def _iv_latex(lo, hi, lo_open: bool, hi_open: bool, *, degrees: bool) -> str:
    """An interval, with the degree sign only where the endpoints are angles.

    Most intervals here cut the domain −180°…180°, so they carry it. The range of
    f does not: those endpoints are values of f, and a degree sign on them says
    something false. Hence no default — the caller has to know which it has."""
    lb, rb = ("(" if lo_open else "["), (")" if hi_open else "]")
    deg = r"^\circ" if degrees else ""
    return rf"{lb}{lo}{deg};\ {hi}{deg}{rb}"


def _open_union_latex(ivs) -> str:
    return r"\ \cup\ ".join(
        _iv_latex(lo, hi, True, True, degrees=True) for lo, hi in ivs
    )


def _gen(rng: random.Random) -> dict:
    abs_a, q = rng.choice(_FQ)
    b = rng.choice(_B)
    # with b = 1, g·f′ = −a·sin²x never goes negative when a < 0, so 7.4.1 would
    # have no solution
    a = abs_a * (rng.choice((1, -1)) if b != 1 else 1)
    s = rng.choice(_SHIFT[b])
    # the cos level −q/a for f ≤ 0, and the angle B in [0°; 180°] with cos B = it
    boundary = tg.special_angle(tg.cos_level(a, q))

    # 7.1 range of f — an interval of f's values, so no degree sign on its ends
    lo, hi = tg.range_bounds(a, q)
    range_set = sympy.Interval(lo, hi)
    range_latex = _iv_latex(lo, hi, False, False, degrees=False)

    # 7.3 f increasing: f′ = −a sin x > 0
    incr_ivs, incr_set = tg.sine_product_positive(-a, (1,))
    incr_latex = _open_union_latex(incr_ivs)

    # 7.4.1 g·f′ < 0 ⇔ a·sin(bx)·sin x > 0  (f′ = −a sin x)
    prod_ivs, prod_set = tg.sine_product_positive(a, (b, 1))
    prod_latex = _open_union_latex(prod_ivs)

    # 7.4.2 f ≤ 0 ⇔ a·cos x ≤ −q: cos x ≤ c when a > 0, cos x ≥ c when a < 0
    fneg_set = tg.cos_at_most_zero(a, boundary)
    if a > 0:
        fneg_latex = (
            _iv_latex(-180, -boundary, False, False, degrees=True)
            + r"\ \cup\ "
            + _iv_latex(boundary, 180, False, False, degrees=True)
        )
    else:
        fneg_latex = _iv_latex(-boundary, boundary, False, False, degrees=True)

    # 7.5 shift g right by s°: h = sin(b(x − s°)) → a single ±sin/±cos
    shift_expr = tg.shifted_sine(b, s)

    return {
        "a": a,
        "q": q,
        "b": b,
        "shift_deg": s,
        "boundary": boundary,
        "f_latex": _f_latex(a, q),
        "g_latex": rf"\sin {b}x" if b != 1 else r"\sin x",
        "range_latex": range_latex,
        "incr_latex": incr_latex,
        "prod_latex": prod_latex,
        "fneg_latex": fneg_latex,
        "shift_latex": sympy.latex(shift_expr),
        "answer_range": range_set,  # 7.1
        "answer_period": sympy.Integer(360 // b),  # 7.2
        "answer_increasing": incr_set,  # 7.3
        "answer_prod_negative": prod_set,  # 7.4.1
        "answer_f_nonpositive": fneg_set,  # 7.4.2
        "answer_shift": shift_expr,  # 7.5
    }


trig_graph_analysis = Problem(
    id="trig_graph_analysis",
    type_id="trig_graph_analysis",
    name="Trig graphs — range, period, increasing, sign intervals, a right shift (Q7)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "set_solution",
            "marks_possible": 1,
            "param_key": "answer_range",
            "part": "range",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_period",
            "part": "period",
        },
        {
            "kind": "set_solution",
            "marks_possible": 1,
            "param_key": "answer_increasing",
            "part": "increasing",
        },
        {
            "kind": "set_solution",
            "marks_possible": 2,
            "param_key": "answer_prod_negative",
            "part": "prod_negative",
        },
        {
            "kind": "set_solution",
            "marks_possible": 3,
            "param_key": "answer_f_nonpositive",
            "part": "f_le_0",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "answer_shift",
            "part": "shift",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 May/June P2",
        question="7",
        marks=10,
    ),
)


OPS = tg.OPS


def model(p: dict) -> ProblemModel:
    """f = a cos x + q and g = sin(bx) on [−180°; 180°]: the range of f, the period
    of g, where f′ = −a sin x > 0, where g·f′ < 0 (a·sin(bx)·sin x > 0), where
    f ≤ 0 (cos x against −q/a), and g shifted s° right."""
    a, q, b = p["a"], p["q"], p["b"]
    lo, hi = tg.range_bounds(a, q)
    incr_ivs, _ = tg.sine_product_positive(-a, (1,))
    prod_ivs, _ = tg.sine_product_positive(a, (b, 1))
    return ProblemModel(
        problem_id=trig_graph_analysis.id,
        givens={"a": a, "q": q, "b": b, "s": p["shift_deg"]},
        asks=(
            Ask(
                "range",
                (
                    Move(
                        "range_bounds",
                        {"a": "a", "q": "q"},
                        {"range_lo": lo, "range_hi": hi},
                    ),
                    Move(
                        "closed_interval",
                        {"lo": "range_lo", "hi": "range_hi"},
                        {"answer_range": p["answer_range"]},
                    ),
                ),
                answers=("answer_range",),
            ),
            Ask(
                "period",
                (Move("period", {"n": "b"}, {"answer_period": p["answer_period"]}),),
                answers=("answer_period",),
            ),
            Ask(
                "increasing",
                (
                    Move("cos_derivative", {"a": "a"}, {"fprime_coeff": -a}),
                    Move(
                        "sine_product_positive",
                        {"coeff": "fprime_coeff", "freqs": (1,)},
                        {
                            "incr_intervals": incr_ivs,
                            "answer_increasing": p["answer_increasing"],
                        },
                    ),
                ),
                answers=("answer_increasing",),
            ),
            Ask(
                "prod_negative",
                (
                    Move(
                        "sine_product_positive",
                        {"coeff": "a", "freqs": (b, 1)},
                        {
                            "prod_intervals": prod_ivs,
                            "answer_prod_negative": p["answer_prod_negative"],
                        },
                    ),
                ),
                answers=("answer_prod_negative",),
            ),
            Ask(
                "f_le_0",
                (
                    Move(
                        "cos_level",
                        {"a": "a", "q": "q"},
                        {"level": tg.cos_level(a, q)},
                    ),
                    Move("special_angle", {"c": "level"}, {"boundary": p["boundary"]}),
                    Move(
                        "cos_at_most_zero",
                        {"a": "a", "boundary": "boundary"},
                        {"answer_f_nonpositive": p["answer_f_nonpositive"]},
                    ),
                ),
                answers=("answer_f_nonpositive",),
            ),
            Ask(
                "shift",
                (
                    Move(
                        "shifted_sine",
                        {"b": "b", "s": "s"},
                        {"answer_shift": p["answer_shift"]},
                    ),
                ),
                answers=("answer_shift",),
            ),
        ),
    )


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    engine = Engine(
        registry=InMemoryRegistry({trig_graph_analysis.id: trig_graph_analysis})
    )
    keys = [
        "answer_range",
        "answer_period",
        "answer_increasing",
        "answer_prod_negative",
        "answer_f_nonpositive",
        "answer_shift",
    ]
    for seed in range(6):
        inst = engine.instantiate(trig_graph_analysis.id, seed=seed)
        p = inst.params
        print(
            f"seed {seed}: f={p['f_latex']}, g={p['g_latex']}, shift {p['shift_deg']}° "
            f"→ h={p['shift_latex']}"
        )
        attempt = SolutionAttempt(steps=[SubmittedStep(p[k]) for k in keys])
        r = inst.verifier.rate(attempt)
        print(f"  all-correct → {r.marks_awarded}/{r.marks_possible} ok={r.is_correct}")
