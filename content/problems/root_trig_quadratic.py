"""
Trigonometry — ``root_trig_quadratic`` (2024 Nov P2 Q6.2, 6 marks).

Solve f(x) = d on an interval, where f is a square root of a quadratic in one
ratio r (sin x or cos x), with its middle term written as a reduction:

    f(x) = √(6 sin²x − 11 cos(90° + x) + 7) = 2,  x ∈ (0°; 360°)      the source's

The method: square both sides; reduce, cos(90° + x) = −sin x; factorise the
quadratic in r; reject a root outside [−1; 1]; then the reference angle and its
quadrants on the interval. Squaring brings in no false roots here: d > 0, so a
solution of the squared equation makes the root d, not −d.

**The draw.**

- r is sin x (the source's) or cos x. The reduced term is one of six per ratio:
  90° ± x, 180° ± x, 360° − x or −x, under the co-ratio or the ratio itself.
- After squaring and reducing, the quadratic is A r² + P r + K = 0, with
  A ∈ 1..6 and P, K ∈ ±1..12, no common factor, two distinct rational roots, and
  at least one in [−1; 1].
- d is 1, 2 or 3, and the printed constant is K + d², never 0.
- Half the draws keep one root and reject the other (the source's kind). The
  other half keep both, so there are two values of r to solve.
- The kept value is drawn first, evenly, then a case that keeps it. By case, ±1
  is the kept root of 112 of the 208 one-root cases. ±1 and ±1/2 (exact angles)
  stay at the drawn rate, and the memo gives those angles exactly.
- The interval is (0°; 360°) (the source's) or [−180°; 180°]. A draw with no
  solution in it (cos x = 1 on the open interval, with nothing else) is redrawn.

Engine-graded: the solution set (2, the memo's last two ticks), a mark per angle
up to 2. Squaring, reducing, factorising and the rejection are hand-marked
lines (4).
"""

from __future__ import annotations

import math
import random
from fractions import Fraction

from content.steps import trig_ratios as tr
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

RATIOS = ("sin", "cos")
# (fn, base, sign): fn(base° + sign·x), each ± the ratio its key names
REDUCTIONS = {
    "sin": (
        ("cos", 90, 1),
        ("cos", 90, -1),
        ("sin", 180, -1),
        ("sin", 180, 1),
        ("sin", 360, -1),
        ("sin", 0, -1),
    ),
    "cos": (
        ("sin", 90, 1),
        ("sin", 90, -1),
        ("cos", 180, -1),
        ("cos", 180, 1),
        ("cos", 360, -1),
        ("cos", 0, -1),
    ),
}
# (lo, hi, closed)
INTERVALS = ((0, 360, False), (-180, 180, True))
KINDS = ("one", "both")


def _cases() -> dict:
    """kind → the kept value(s) → [(A, P, K)] for A r² + P r + K = 0."""
    out: dict = {"one": {}, "both": {}}
    for a in range(1, 7):
        for p in (n for n in range(-12, 13) if n):
            for k in (n for n in range(-12, 13) if n):
                if math.gcd(a, abs(p), abs(k)) != 1:
                    continue
                disc = p * p - 4 * a * k
                root = math.isqrt(disc) if disc > 0 else 0
                if disc <= 0 or root * root != disc:
                    continue
                roots = sorted(Fraction(-p + s * root, 2 * a) for s in (-1, 1))
                kept = tuple(r for r in roots if -1 <= r <= 1)
                if kept:
                    kind = "one" if len(kept) == 1 else "both"
                    out[kind].setdefault(kept, []).append((a, p, k))
    return out


CASES = _cases()


def _letter(ratio: str):
    return tr.S if ratio == "sin" else tr.C


def _results(p: dict) -> dict:
    letter = _letter(p["ratio"])
    red = tr.reduce_quarter(*p["red"], tr.S, tr.C)
    poly = tr.squared_quadratic(p["a"], letter, p["b"], red, p["c"], p["d"])
    roots = tr.quadratic_roots(poly, letter)
    kept = tr.ratio_range(roots)
    lo, hi, closed = p["interval"]
    xs = tr.ratio_angles(p["ratio"], kept, lo, hi, closed)
    return {
        "red_value": red,
        "poly": poly,
        "roots": roots,
        "kept": kept,
        "answer_x": xs,  # least first; graded as a set
    }


def _gen(rng: random.Random) -> dict:
    while True:
        ratio = rng.choice(RATIOS)
        red = rng.choice(REDUCTIONS[ratio])
        eps = tr.reduce_quarter(*red, tr.S, tr.C) / _letter(ratio)  # ±1
        by_kept = CASES[rng.choice(KINDS)]
        a, p_lin, k = rng.choice(by_kept[rng.choice(sorted(by_kept))])
        d = rng.choice([d for d in (1, 2, 3) if k + d * d != 0])
        params = {
            "ratio": ratio,
            "red": red,
            "a": a,
            "b": int(p_lin * eps),
            "c": k + d * d,
            "d": d,
            "interval": rng.choice(INTERVALS),
        }
        params |= _results(params)
        if params["answer_x"]:
            return params


root_trig_quadratic = Problem(
    id="root_trig_quadratic",
    type_id="trigonometry",
    name="A root of a quadratic in sin x or cos x equals d: solve on an interval",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "set_equality", "marks_possible": 2, "param_key": "answer_x"},
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="6.2", marks=6),
)


OPS = tr.OPS


def model(p: dict) -> ProblemModel:
    """Reduce the middle term; square and gather; the quadratic's roots; the ones
    a ratio can take; their angles on the interval."""
    rfn, base, sign = p["red"]
    lo, hi, closed = p["interval"]
    return ProblemModel(
        problem_id=root_trig_quadratic.id,
        givens={
            "fn": p["ratio"],
            "letter": _letter(p["ratio"]),
            "rfn": rfn,
            "base": base,
            "sign": sign,
            "S": tr.S,
            "C": tr.C,
            "a": p["a"],
            "b": p["b"],
            "c": p["c"],
            "d": p["d"],
            "lo": lo,
            "hi": hi,
            "closed": closed,
        },
        asks=(
            Ask(
                "solve",
                (
                    Move(
                        "reduce_quarter",
                        {"fn": "rfn", "base": "base", "sign": "sign", "s": "S"}
                        | {"c": "C"},
                        {"red_value": p["red_value"]},
                    ),
                    Move(
                        "squared_quadratic",
                        {"a": "a", "letter": "letter", "b": "b", "red": "red_value"}
                        | {"c": "c", "d": "d"},
                        {"poly": p["poly"]},
                    ),
                    Move(
                        "quadratic_roots",
                        {"poly": "poly", "letter": "letter"},
                        {"roots": p["roots"]},
                    ),
                    Move("ratio_range", {"roots": "roots"}, {"kept": p["kept"]}),
                    Move(
                        "ratio_angles",
                        {"fn": "fn", "values": "kept", "lo": "lo", "hi": "hi"}
                        | {"closed": "closed"},
                        {"answer_x": p["answer_x"]},
                    ),
                ),
                answers=("answer_x",),
            ),
        ),
    )
