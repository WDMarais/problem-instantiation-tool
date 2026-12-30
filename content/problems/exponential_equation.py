"""
Q1 Algebra Extensions, archetype 3 — ``exponential_equation``.

Solve  k^(2x) + b·k^x + c = 0  by the substitution  u = k^x.  The equation
becomes a quadratic  u² + b·u + c = 0; its roots are *candidate* substitution
values. But  k^x > 0  for every real x, so any **non-positive u is rejected**
before back-substituting  x = log_k(u).  The assessed skill is that guard plus
the variable-change round trip — not the quadratic algebra (that is
``quadratic_roots``, already built). So the answer is decomposed into the three
decisions a marker rewards:

  1. the **candidate u-values** — roots of the quadratic in u
     (``set_equality``, 2 marks, partial credit), and
  2. the **valid u-values** — those with u > 0, the rejection guard in isolation
     (``set_equality``, 1 mark), and
  3. the **x-roots** — back-substituted  x = log_k(u)  for each valid u
     (``set_equality``, 1 mark).

This extends the value-plus-reason shape of ``surd_equation`` with a *new* twist:
the final answer lives in a **different variable** than the candidates. Step 2 is
the surd-style subset guard (valid ⊆ candidate); step 3 is the back-substitution
that surd never needed (its candidates were already in x). See memory
``project-quadratic-inequality-region-signal``.

**Construction (backward, so u stays a clean power of k).** Pick a small base
k ∈ {2, 3, 5} and build a monic quadratic in u with known roots: a valid root
u₁ = k^m (m a small non-negative integer, so x = m is a clean integer) and, in
the teaching case, a rejected root u₂ ≤ 0. Then b = −(u₁+u₂), c = u₁·u₂ are
integers. The rejected root is drawn from {−5, …, 0} — non-positive, so it
exercises the full "u ≤ 0" rejection, not just "u < 0".

**The false-shortcut guard.** A rejected non-positive root is *always* smaller
than the valid positive one, so "reject the smaller root" would pass every
single-rejection item by accident. The generator therefore draws a both-valid
case (~30%) — two positive powers of k, *both* kept, two x-answers — so the
smaller root must sometimes be retained. Same honesty device as ``surd_equation``.

**The method as a model** (``model``, ``split_model``) starts from the printed
equation, not from the draw: the exponent split where it is folded, the quadratic in
u, its roots, the positive ones, and x from each.
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import exponents
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = exponents.OPS

_BASES = (2, 3, 5)


def _fmt_terms(terms: list[tuple[int, str]]) -> str:
    """Render signed polynomial terms. ``terms`` is (coefficient, latex factor);
    an empty factor is the constant term. Leading sign is bare, later terms get
    an infix ``+``/``-``; unit coefficients on a factor drop the ``1``."""
    out = ""
    for i, (coef, factor) in enumerate(terms):
        if coef == 0:
            continue
        magnitude = abs(coef)
        if factor:
            # \cdot is mandatory: the factor is a power whose base is a digit, so
            # "2" + "2^{x}" would read as "22^{x}" without a separator.
            body = factor if magnitude == 1 else rf"{magnitude} \cdot {factor}"
        else:
            body = str(magnitude)
        if i == 0:
            out += f"-{body}" if coef < 0 else body
        else:
            out += f" {'-' if coef < 0 else '+'} {body}"
    return out


def _gen(rng: random.Random) -> dict:
    k = rng.choice(_BASES)

    if rng.random() < 0.7:
        # teaching case: one valid power of k, one rejected non-positive root.
        m = rng.randint(0, 2)
        u1 = k**m
        u2 = rng.randint(-5, 0)  # non-positive → rejected (k^x can't be ≤ 0)
        candidates = (u2, u1)
        valid = (u1,)
        x_roots = (m,)
    else:
        # both-valid case: two positive powers of k, both kept (two x-answers).
        m1, m2 = rng.sample(range(0, 3), 2)
        u1, u2 = k**m1, k**m2
        candidates = tuple(sorted((u1, u2)))
        valid = candidates
        x_roots = (m1, m2)

    b_coef = -(candidates[0] + candidates[1])
    c_coef = candidates[0] * candidates[1]

    equation_latex = (
        _fmt_terms([(1, f"{k}^{{2x}}"), (b_coef, f"{k}^{{x}}"), (c_coef, "")]) + " = 0"
    )

    rejected = tuple(u for u in candidates if u not in valid)

    return {
        "base": k,
        "b_coef": b_coef,
        "c_coef": c_coef,
        "candidate_u": frozenset(candidates),
        "valid_u": frozenset(valid),
        "rejected_u": frozenset(rejected),
        "x_roots": frozenset(x_roots),
        "equation_latex": equation_latex,
    }


def _gen_split(rng: random.Random) -> dict:
    """The same equation with the middle coefficient folded into the exponent.

    Papers print this item as  k^(2x) − k^(x+j) + c = 0, where splitting
    k^(x+j) = k^j·k^x is an exponent-law step *before* the substitution — and its
    own mark. Folding needs b = −k^j exactly, which is a constraint on the draw
    rather than on the printing, so this is a second problem rather than a display
    branch of the first: u₁ + u₂ = k^j with u₁ = k^m fixes u₂ = k^j − k^m.

    **It cannot draw the both-valid case**, and that is arithmetic, not an
    oversight: k^a + k^b is a power of k only when a = b, which would make the two
    roots equal. So j ≤ m, u₂ ≤ 0, and the rejected root is always the smaller one
    — exactly the false shortcut ``exponential_equation``'s both-valid draw exists
    to close. Use this one for paper shape; the sibling stays the drill.
    """
    while True:
        k = rng.choice(_BASES)
        m = rng.randint(2, 6)
        if k**m > 125:  # u₁ = k^m, and the equation has to stay readable
            continue
        j = rng.randint(1, 3)
        u1 = k**m
        # Two sign families, because one alone is a twelve-question pool.
        #   −k^(x+j):  u₁ + u₂ = +k^j  ⇒  u₂ = k^j − k^m, so j ≤ m is forced
        #   +k^(x+j):  u₁ + u₂ = −k^j  ⇒  u₂ = −k^j − k^m, and j is free
        # Either way u₂ ≤ 0 and is the rejected root (see the docstring).
        minus = rng.random() < 0.5
        if minus and j > m:
            continue
        u2 = (k**j if minus else -(k**j)) - k**m
        # the quadratic in u must still be factorisable by inspection, which is
        # what the item asks for: a student hunting factors of a four-figure
        # constant is doing arithmetic, not the substitution being assessed
        if abs(u1 * u2) > 1000:
            continue
        break

    candidates = tuple(sorted((u2, u1)))
    b_coef = -(u1 + u2)  # ∓k^j, a power of k by construction
    c_coef = u1 * u2

    const = "" if c_coef == 0 else f" {'-' if c_coef < 0 else '+'} {abs(c_coef)}"
    middle = f"{'-' if b_coef < 0 else '+'} {k}^{{x + {j}}}"
    equation_latex = f"{k}^{{2x}} {middle}{const} = 0"

    return {
        "base": k,
        "b_coef": b_coef,
        "c_coef": c_coef,
        "fold_exponent": j,  # the template's cue to show the splitting line
        "candidate_u": frozenset(candidates),
        "valid_u": frozenset((u1,)),
        "rejected_u": frozenset((u2,)),
        "x_roots": frozenset((m,)),
        "equation_latex": equation_latex,
    }


def _split_moves(r) -> tuple[Move, ...]:
    """±k^(x+j) = ±k^j · k^x: the middle coefficient."""
    return (
        Move(
            "split",
            {"base": "base", "offset": "fold_exponent", "sign": "sign"},
            {"b_coef": r["b_coef"]},
        ),
    )


def _u_moves(r) -> tuple[Move, ...]:
    """The substitution, from the coefficients of k^(2x) + b·k^x + c."""
    return (
        Move("in_u", {"a": 1, "b": "b_coef", "c": "c_coef"}, {"in_u": r["in_u"]}),
        Move("u_roots", {"quadratic": "in_u"}, {"candidate_u": r["candidate_u"]}),
        Move("positive_only", {"values": "candidate_u"}, {"valid_u": r["valid_u"]}),
        Move(
            "equate_each",
            {"values": "valid_u", "base": "base"},
            {"x_roots": r["x_roots"]},
        ),
    )


def _solved(problem_id: str, givens: dict, moves) -> ProblemModel:
    """The one ask with ``moves(r)`` as its method, each result the ops' own worked
    forwards from the givens."""

    def built(r) -> ProblemModel:
        ask = Ask("solve", moves(r), answers=("candidate_u", "valid_u", "x_roots"))
        return ProblemModel(problem_id, givens, (ask,))

    return built(replay(built(defaultdict(lambda: None)), OPS))


def model(params: dict) -> ProblemModel:
    """k^(2x) + b·k^x + c = 0 as a problem model: k, b and c, one ask."""
    givens = {name: params[name] for name in ("base", "b_coef", "c_coef")}
    return _solved("exponential_equation", givens, _u_moves)


def split_model(params: dict) -> ProblemModel:
    """k^(2x) ± k^(x+j) + c = 0 as a problem model: k, j, the sign and c, one ask."""
    givens = {name: params[name] for name in ("base", "fold_exponent", "c_coef")}
    givens["sign"] = 1 if params["b_coef"] > 0 else -1
    return _solved(
        "exponential_equation_split", givens, lambda r: _split_moves(r) + _u_moves(r)
    )


exponential_equation = Problem(
    id="exponential_equation",
    type_id="exponential_equation",
    name="Solve k^(2x)+b·k^x+c=0 via u=k^x (reject u≤0, then back-substitute)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "set_equality",
            "marks_possible": 2,
            "param_key": "candidate_u",
            "pad": "solutions",
            "asks": "the roots of the quadratic equation",
        },
        {
            "kind": "set_equality",
            "marks_possible": 1,
            "param_key": "valid_u",
            "pad": "solutions",
            "asks": "the roots the power can equal",
        },
        {
            "kind": "set_equality",
            "marks_possible": 1,
            "param_key": "x_roots",
            "pad": "solutions",
            "asks": "$x$",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 Nov P1",
        question="1.1.4",
        marks=4,  # solve quadratic in u (2) + reject u≤0 (1) + back-substitute (1)
    ),
)

exponential_equation_split = Problem(
    id="exponential_equation_split",
    type_id="exponential_equation",
    name="Solve k^(2x)−k^(x+j)+c=0 (split the exponent, then u=k^x)",
    artifact_type="practice",
    problem_spec=_gen_split,
    verifier_spec=[
        {
            "kind": "set_equality",
            "marks_possible": 2,
            "param_key": "candidate_u",
            "pad": "solutions",
            "asks": "the roots of the quadratic equation",
        },
        {
            "kind": "set_equality",
            "marks_possible": 1,
            "param_key": "valid_u",
            "pad": "solutions",
            "asks": "the roots the power can equal",
        },
        {
            "kind": "set_equality",
            "marks_possible": 1,
            "param_key": "x_roots",
            "pad": "solutions",
            "asks": "$x$",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2024 Nov P1",
        question="1.1.4",
        marks=5,  # the sibling's 4, plus the exponent-law split this one asks for
    ),
)


if __name__ == "__main__":
    from content.problems._demo import show_rating
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    engine = Engine(
        registry=InMemoryRegistry({exponential_equation.id: exponential_equation})
    )

    for seed in (1, 3, 5):
        inst = engine.instantiate(exponential_equation.id, seed=seed)
        p = inst.params
        print(f"=== seed {seed} ===")
        print(f"  Solve     : {p['equation_latex']}")
        print(f"  Candidates: {sorted(p['candidate_u'])}   base={p['base']}")
        print(
            f"  Valid u   : {sorted(p['valid_u'])}   "
            f"Rejected: {sorted(p['rejected_u'])}   x: {sorted(p['x_roots'])}"
        )
        show_rating(
            "Solve+reject+back-sub",
            inst,
            p["candidate_u"],
            p["valid_u"],
            p["x_roots"],
        )
        show_rating(
            "Forgot to reject u≤0 ",
            inst,
            p["candidate_u"],
            p["candidate_u"],
            p["x_roots"],
        )
