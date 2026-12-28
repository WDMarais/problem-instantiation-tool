"""
Trigonometry — ``triple_angle_quotient`` (2023 Nov P2 Q5.4, 6 marks).

Simplify a quotient to a single ratio, where the numerator is a sum or difference
of f 3x and f x (f is sin or cos):

    (sin 3x + sin x) / (cos 2x + 1) = 2 sin x          the source's
    (cos x − cos 3x) / (1 − cos 2x) = 2 cos x
    (sin 3x − sin x) / (cos 3x + cos x) = tan x
    (sin 3x + sin x) / (cos 3x + cos x) = tan 2x       …

The method: write 3x = 2x + x and x = 2x − x, so that the compound-angle
expansions leave ±2 times one product; write cos 2x so that the constant cancels;
then sin 2x = 2 sin x cos x and cancel. The denominator is 1 ± cos 2x (the source's
kind) or a second such sum, half the draws each, and only the pairs that reduce to
one ratio (k·sin x, k·cos x, k·tan x or k·tan 2x) are in the pool: 14 of them.
A 1/tan, or a cos 2x left over, is not a single ratio, so those draws are
ill-posed for the instruction. A bare sin 2x or cos 2x denominator is left out by
design: it cancels without the double angle the source's denominator asks for.

The answer is graded (1 mark, the memo's last tick) with ``answer_form=
"single_ratio"``: SymPy does not apply sum-to-product on construction, so copying
the quotient back off the page stays a quotient and fails the gate. The working
(5) is hand-marked.
"""

from __future__ import annotations

import random

from content.steps import trig_ratios as tr
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (sign of f 3x, sign of f x): a sum, or a difference either way round
SIGNS = ((1, 1), (1, -1), (-1, 1))
# (sign of cos 2x, sign of the constant): cos 2x + 1, 1 − cos 2x, cos 2x − 1
DOUBLE_SIGNS = ((1, 1), (-1, 1), (1, -1))
FNS = ("sin", "cos")


def _results(num: tuple, den: tuple) -> dict:
    """The moves' results for a numerator (fn, s3, s1) and a denominator
    ("double", s2, s0) or ("sum", fn, s3, s1); raises NotASingleRatioError."""
    num_c = tr.about_2x(*num)
    den_c = (
        tr.cos_double_const(*den[1:]) if den[0] == "double" else tr.about_2x(*den[1:])
    )
    q = tr.divide(num_c, den_c)
    q_sub = tr.expand_sin_double(q)
    return {
        "num_c": num_c,
        "den_c": den_c,
        "q": q,
        "q_sub": q_sub,
        "answer": tr.as_ratio(q_sub),
    }


def _pool() -> dict:
    """kind → numerator fn → the (numerator, denominator) pairs with a single-ratio
    answer."""
    nums = [(f, s3, s1) for f in FNS for s3, s1 in SIGNS]
    dens = {
        "double": [("double", s2, s0) for s2, s0 in DOUBLE_SIGNS],
        "sum": [("sum", *n) for n in nums],
    }
    pool: dict = {}
    for kind, ds in dens.items():
        for n in nums:
            for d in ds:
                if d[1:] == n:
                    continue
                try:
                    _results(n, d)
                except tr.NotASingleRatioError:
                    continue
                pool.setdefault(kind, {}).setdefault(n[0], []).append((n, d))
    return pool


POOL = _pool()


def _lead_first(rng: random.Random, lead: int, other: int) -> bool:
    """Is the leading term (f 3x, or cos 2x) printed first? A sum either way
    round; a difference with its + term first."""
    return rng.random() < 0.5 if lead > 0 and other > 0 else lead > 0


def params_of(num: tuple, den: tuple, num_lead_first, den_lead_first) -> dict:
    """A numerator over a denominator (as in ``_results``), and which term of each
    is printed first."""
    return {
        "num": num,
        "den": den,
        "num_lead_first": num_lead_first,
        "den_lead_first": den_lead_first,
        **_results(num, den),
    }


# one draw per run of moves the model can have (content.model_catalogue.Family)
SCENARIOS = {
    "cos 2x and a constant below": params_of(
        ("cos", -1, 1), ("double", -1, 1), False, False
    ),
    "a sum about 2x below": params_of(
        ("sin", -1, 1), ("sum", "cos", 1, 1), False, False
    ),
}


def _gen(rng: random.Random) -> dict:
    kind = rng.choice(sorted(POOL))
    fn = rng.choice(sorted(POOL[kind]))
    num, den = rng.choice(POOL[kind][fn])
    num_first = _lead_first(rng, num[1], num[2])
    den_first = _lead_first(rng, den[-2], den[-1])
    return params_of(num, den, num_first, den_first)


triple_angle_quotient = Problem(
    id="triple_angle_quotient",
    type_id="trigonometry",
    name="Simplify a quotient of f 3x ± f x to a single trig ratio",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer",
            "answer_form": "single_ratio",
        }
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P2", question="5.4", marks=6),
)


OPS = tr.OPS


def model(p: dict) -> ProblemModel:
    """The numerator about 2x; the denominator about 2x or by a cos 2x that cancels
    the constant; divide; sin 2x = 2 sin x cos x where it helps; read off the
    ratio."""
    fn, s3, s1 = p["num"]
    den = p["den"]
    givens = {"fn": fn, "s3": s3, "s1": s1}
    den_out = {"den_c": p["den_c"]}
    if den[0] == "double":
        givens |= {"s2": den[1], "s0": den[2]}
        den_move = Move("cos_double_const", {"s2": "s2", "s0": "s0"}, den_out)
    else:
        givens |= {"dfn": den[1], "ds3": den[2], "ds1": den[3]}
        den_move = Move("about_2x", {"fn": "dfn", "s3": "ds3", "s1": "ds1"}, den_out)
    return ProblemModel(
        problem_id=triple_angle_quotient.id,
        givens=givens,
        asks=(
            Ask(
                "simplify",
                (
                    Move(
                        "about_2x",
                        {"fn": "fn", "s3": "s3", "s1": "s1"},
                        {"num_c": p["num_c"]},
                    ),
                    den_move,
                    Move("divide", {"num": "num_c", "den": "den_c"}, {"q": p["q"]}),
                    Move("expand_sin_double", {"q": "q"}, {"q_sub": p["q_sub"]}),
                    Move("as_ratio", {"q": "q_sub"}, {"answer": p["answer"]}),
                ),
                answers=("answer",),
            ),
        ),
    )
