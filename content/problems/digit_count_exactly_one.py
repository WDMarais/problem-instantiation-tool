"""
Counting & probability — ``digit_count_exactly_one`` (the shared-stem Q11).

One range of three-digit numbers carries both sub-parts:

    11.1  How many numbers in [k00+1, 999] have exactly one digit equal to t?   (4)
    11.2  P(a number in the range does NOT satisfy 11.1)                        (3)

The range starts just above ``k00``, so the hundreds digit H runs over {k, …, 9}. The
digit ``t`` is drawn separately from ``k``, so it may or may not be one of the
hundreds digits (the source has t = k = 5; tying them would make every answer a
function of one number). Counting "exactly one t" over [k00, 999], with
``h = 1`` when t ∈ {k, …, 9} and 0 otherwise:

    H = t, T ≠ t, U ≠ t : h · 9 · 9           = 81h
    H ≠ t, T = t, U ≠ t : (10 − k − h) · 1 · 9
    H ≠ t, T ≠ t, U = t : (10 − k − h) · 9 · 1

then ``k00`` itself (digits k, 0, 0) is dropped when it has exactly one t, which is
when t = k. For t = k = 5 this is 81 + 2·36 − 1 = 152, matching the source. The
range holds ``total = 999 − 100k`` numbers, so the complement probability is

    answer_11_2 = (total − answer_11_1) / total.

Both answers are exact (integer count; SymPy ``Rational`` probability). This is a
COMPOUND (shared-stem) problem — one instance drives both sub-parts off the same
range and digit, so 11.2's total and complement use the very count 11.1 asks for.
Well-posed for every draw, so no F1 scope predicate.

Engine-graded canonical total = 2: the count (11.1) and the probability (11.2), one
mark each. The casework lines (11.1) and the total/complement setup (11.2) are
hand-marked method the engine cannot see behind the final values.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_K_CHOICES = tuple(range(1, 9))  # range [k00+1, 999], hundreds H ∈ {k..9}
_T_CHOICES = tuple(range(10))  # the digit counted, drawn independently of k


def _gen(rng: random.Random) -> dict:
    k = rng.choice(_K_CHOICES)
    t = rng.choice(_T_CHOICES)
    start = 100 * k + 1
    end = 999
    total = end - start + 1  # 999 − 100k
    h = 1 if k <= t else 0  # can the hundreds digit be t?
    others = 10 - k - h  # hundreds digits that are not t
    drop = 1 if t == k else 0  # k00 (digits k, 0, 0) has exactly one t
    count = 81 * h + 18 * others - drop  # exactly one t in [start, 999]
    prob_not = sympy.Rational(total - count, total)
    return {
        "k": k,
        "t": t,
        "start": start,
        "end": end,
        "total": total,
        "hundreds_can_be_t": bool(h),
        "other_hundreds": others,
        "drop_k00": bool(drop),
        "answer_11_1": count,
        "answer_11_2": prob_not,
    }


digit_count_exactly_one = Problem(
    id="digit_count_exactly_one",
    type_id="digit_count_exactly_one",
    name="Three-digit numbers with exactly one given digit — count + complement",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_11_1",
            "part": "count",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_11_2",
            "part": "complement_probability",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 May/June P1",
        question="11",  # shared stem, 11.1 + 11.2
        marks=7,
    ),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    engine = Engine(
        registry=InMemoryRegistry({digit_count_exactly_one.id: digit_count_exactly_one})
    )

    def _brute(t: int, start: int) -> int:
        return sum(1 for n in range(start, 1000) if str(n).count(str(t)) == 1)

    for seed in (1, 3, 5, 7):
        inst = engine.instantiate(digit_count_exactly_one.id, seed=seed)
        p = inst.params
        ok = _brute(p["t"], p["start"]) == p["answer_11_1"]
        print(
            f"seed {seed}: t={p['t']} range [{p['start']},999] "
            f"count={p['answer_11_1']} (brute ok={ok}) "
            f"P(not)={p['answer_11_2']} (~{float(p['answer_11_2']):.2f})"
        )
        attempt = SolutionAttempt(
            steps=[SubmittedStep(p["answer_11_1"]), SubmittedStep(p["answer_11_2"])]
        )
        r = inst.verifier.rate(attempt)
        print(f"  all-correct → {r.marks_awarded}/{r.marks_possible} ok={r.is_correct}")
