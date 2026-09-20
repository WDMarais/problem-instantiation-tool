"""
Probability, counting principle — ``counting_arrangements`` (P1 Q10.3).

Arrangements of ``n`` **distinct** objects in a row, graded as a single exact
integer. Three variants exercise the fundamental counting principle and the two
classic restriction techniques:

- ``counting_all``          — every arrangement:            n!
- ``counting_together``     — a named block of k stays together:  k!·(n−k+1)!
- ``counting_not_together`` — a named pair is never adjacent:      n! − 2·(n−1)!

The ``together`` count treats the k designated objects as one unit — (n−k+1)
units permute in (n−k+1)! ways, and the block permutes internally in k! ways. The
``not_together`` count is the complement of the two-object block (k = 2).

The objects are distinct, so there are no repeated-letter divisions to worry
about; the arithmetic is pure factorial. ``n`` is kept in [4, 9] so the answers
are exam-plausible and — the point of the test — an exhaustive
``itertools.permutations`` enumeration (≤ 9! = 362 880) can re-derive every count
by a completely different method than the closed form used here.

Nothing is clamped for cosmetics: ``n`` spans its whole band and the answer is
whatever the factorials give.

These answer pools stay narrow by construction, and knowing why matters when
reading a variation sweep. ``counting_all`` answers n! — one small integer in,
one answer out — so its pool can never be wider than its band, and six is what
an exam-plausible band allows. The block size gives ``counting_together`` a
second dimension and a correspondingly wider pool. Widening past that is not a
range change but a question change (identical objects dividing by repeats,
arrangements round a circle, or ordering a subset rather than all of them), and
each of those is a different thing to have learnt.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# Display-only framings — the maths is "n distinct objects in a row" regardless.
# (noun singular/plural, setting phrase). Pure surface variety, like the vertex
# namings in parallelogram_angles; never read by the verifier.
_CONTEXTS: tuple[tuple[str, str, str], ...] = (
    ("book", "books", "on a shelf"),
    ("learner", "learners", "in a row for a photograph"),
    ("car", "cars", "in a parking row"),
    ("trophy", "trophies", "on a display shelf"),
    ("friend", "friends", "on a bench"),
)

# Distinct single-object labels drawn without replacement (read as names/tags in
# the prose). O/I excluded (read as 0/1); enough for the max n.
_LABELS = ("A", "B", "C", "D", "E", "F", "G", "H", "J", "K", "L", "M")

# How many objects are arranged. The ceiling is set by the oracle, not by the
# maths: tests/test_counting_arrangements.py re-derives every answer by
# enumerating all n! permutations, and 9! = 362 880 is about where that stays
# affordable in the suite (10! is ten times the work again). Raising _N_MAX
# means paying for it there first.
_N_MIN, _N_MAX = 4, 9
# Sizes of the block that must stay together. A block of n−1 or more is not a
# restriction any more — every arrangement satisfies it — so k stays below n.
_BLOCK_SIZES = (2, 3, 4)


def _fact(k: int) -> sympy.Integer:
    return sympy.factorial(k)


def _gen_all(rng: random.Random) -> dict:
    n = rng.randint(_N_MIN, _N_MAX)
    noun_sg, noun_pl, setting = rng.choice(_CONTEXTS)
    return {
        "n": n,
        "restriction": "all",
        "labels": list(rng.sample(_LABELS, n)),
        "noun_singular": noun_sg,
        "noun_plural": noun_pl,
        "setting": setting,
        "answer": _fact(n),
    }


def _gen_together(rng: random.Random) -> dict:
    n = rng.randint(_N_MIN, _N_MAX)
    # the block must leave something outside it to be a restriction at all
    k = rng.choice([k for k in _BLOCK_SIZES if k < n])
    noun_sg, noun_pl, setting = rng.choice(_CONTEXTS)
    labels = list(rng.sample(_LABELS, n))
    return {
        "n": n,
        "restriction": "together",
        "block_size": k,
        "labels": labels,
        "designated": labels[:k],  # these k must be adjacent, in any order
        "noun_singular": noun_sg,
        "noun_plural": noun_pl,
        "setting": setting,
        "answer": _fact(k) * _fact(n - k + 1),
    }


def _gen_not_together(rng: random.Random) -> dict:
    n = rng.randint(_N_MIN, _N_MAX)
    noun_sg, noun_pl, setting = rng.choice(_CONTEXTS)
    labels = list(rng.sample(_LABELS, n))
    return {
        "n": n,
        "restriction": "not_together",
        "labels": labels,
        "designated": labels[:2],  # these two must never be adjacent
        "noun_singular": noun_sg,
        "noun_plural": noun_pl,
        "setting": setting,
        "answer": _fact(n) - 2 * _fact(n - 1),  # total − (pair together)
    }


def _spec() -> list[dict]:
    return [{"kind": "numeric_equality", "marks_possible": 1, "param_key": "answer"}]


counting_all = Problem(
    id="counting_all",
    type_id="counting_arrangements",
    name="Total arrangements of distinct objects in a row (n!)",
    artifact_type="practice",
    problem_spec=_gen_all,
    verifier_spec=_spec(),
    corpus_anchor=CorpusAnchor(
        paper="2023 Nov P1",
        question="10.3.1",
        # answer-mark only; the exam's method/answer split is left unset.
    ),
)

counting_together = Problem(
    id="counting_together",
    type_id="counting_arrangements",
    name="Arrangements with a named block kept together (k!·(n−k+1)!)",
    artifact_type="practice",
    problem_spec=_gen_together,
    verifier_spec=_spec(),
    corpus_anchor=CorpusAnchor(
        paper="2023 Nov P1",
        question="10.3.2",
    ),
)

counting_not_together = Problem(
    id="counting_not_together",
    type_id="counting_arrangements",
    name="Arrangements with a named pair never adjacent (n! − 2·(n−1)!)",
    artifact_type="practice",
    problem_spec=_gen_not_together,
    verifier_spec=_spec(),
    corpus_anchor=CorpusAnchor(
        paper="2023 Nov P1",
        question="10.3.2",
    ),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    problems = {
        p.id: p for p in [counting_all, counting_together, counting_not_together]
    }
    engine = Engine(registry=InMemoryRegistry(problems))

    def show(label, inst, answer):
        attempt = SolutionAttempt(steps=[SubmittedStep(answer)])
        r = inst.verifier.rate(attempt)
        print(f"  {label}: {r.marks_awarded}/{r.marks_possible}  ok={r.is_correct}")

    for pid in problems:
        inst = engine.instantiate(pid, seed=3)
        p = inst.params
        ans = int(p["answer"])
        extra = ""
        if p["restriction"] != "all":
            extra = f"  designated={p['designated']}"
        print(f"=== {pid} ===  n={p['n']}  labels={p['labels']}{extra}")
        print(f"  answer = {ans}")
        show("correct", inst, ans)
        # the classic slip: forgetting the internal block permutation (drop k!)
        if p["restriction"] == "together":
            show("forgot k! block perm", inst, int(_fact(p["n"] - p["block_size"] + 1)))
        # or answering the *total* when a restriction was asked
        if p["restriction"] != "all":
            show("ignored restriction (n!)", inst, int(_fact(p["n"])))
