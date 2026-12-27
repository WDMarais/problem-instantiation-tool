"""
Reference example: solve a quadratic by factorising (two graded steps).

The question prints the expanded form, ax² + bx + c = 0, and asks for two things:
the factorisation, then the roots. It used to print a(x − r₁)(x − r₂) = 0 — the
factored form — and ask only for the roots, which meant the factorising mark the
paper allots was paid for a step the question had already done. Drawing the roots
first and computing b and c from them keeps every instance factorisable over the
integers without searching for one.

Design decisions demonstrated:

- **A code generator, because b and c are derived.** Dict specs can only draw
  independent ranges. Roots are drawn, b = −a(r₁ + r₂) and c = a·r₁·r₂ follow, and
  ``factored`` is carried as a param so the first verifier step has something to be
  graded against (``param_key``) rather than the verifier guessing.
- **The factorising step needs ``answer_form``, or it grades nothing.**
  symbolic_equality drives the difference to zero, and the expanded form differs
  from its own factorisation by exactly zero — so without a form gate a student who
  copies the question off the page scores the mark. ``"factorised"`` is the right
  form and ``"product"`` is not: a repeated root gives a(x − r)², a Pow, and a
  ``Mul`` gate would reject correct work. See worksheets/audit_marks.py, which
  found this class of mark by screening for it.
- **set_equality for the roots, with partial credit.** A student who factorises
  correctly and then fumbles one sign has shown the competency the question is
  about; 0/2 overstates that. The roots are marks 2 and 3, the factorisation is
  mark 1, which is the NSC allocation for this item.
- **Roots may repeat, and one of them may be zero.** (x − 3)² and x(x − 5) are both
  ordinary exam quadratics; the variety is deliberate and the form gate is built to
  accept them. Only r₁ = r₂ = 0 is excluded, because a·x² = 0 is already factorised
  and the first step would be unearnable — the same hollow mark this generator was
  changed to close.
- **The method is also a model** (``model``): the factorising line, then the roots
  off it. Which move the first line is depends on the draw: a zero root makes it
  taking out a common factor, opposite roots a difference of squares, and any other
  pair a trinomial: monic, or a monic one times a. Each is an op of its own
  (``content.steps.factorising``). The roots are whole, so a trinomial whose a is not
  common to all three terms (2x² + 5x + 3) is never drawn.
  The model is read from the params and changes nothing the card prints.
- ``leading_coeff`` is in params but not in the answer set. set_equality extracts
  keys starting with "root"; a consumer rendering the question needs a, the
  verifier does not.
"""

from __future__ import annotations

import random

import sympy

from content.steps import factorising, zero_product
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import Problem

_x = sympy.Symbol("x")

OPS = {**factorising.OPS, "each_zero": zero_product.OPS["each_zero"]}


def _factorising_move(params: dict, results: dict) -> Move:
    """The factorising line as the move its shape makes it."""
    if params["c"] == 0:
        return Move("common_factor", {"a": "a", "b": "b"}, results)
    if params["b"] == 0:
        return Move("difference_of_squares", {"a": "a", "c": "c"}, results)
    op = "monic_trinomial" if params["leading_coeff"] == 1 else "scaled_trinomial"
    return Move(op, {"a": "a", "b": "b", "c": "c"}, results)


def model(params: dict) -> ProblemModel:
    """The printed ax² + bx + c = 0 as a problem model: factorise, then the roots."""
    roots = (params["root1"], params["root2"])
    factored = {
        "k": params["leading_coeff"],
        "factors": frozenset(zero_product.factor(r) for r in roots),
    }
    return ProblemModel(
        "quadratic_factor",
        {"a": params["leading_coeff"], "b": params["b"], "c": params["c"]},
        (
            Ask(
                "solve",
                (
                    _factorising_move(params, factored),
                    Move(
                        "each_zero", {"factors": "factors"}, {"roots": frozenset(roots)}
                    ),
                ),
                answers=("k", "factors", "roots"),
            ),
        ),
    )


def params_of(root1: int, root2: int, a: int) -> dict:
    """a(x − root1)(x − root2) = 0 with its expanded coefficients."""
    return {
        "root1": root1,
        "root2": root2,
        "leading_coeff": a,
        "b": -a * (root1 + root2),
        "c": a * root1 * root2,
        "factored": a * (_x - root1) * (_x - root2),
    }


# one draw per run of moves the model can have (content.model_catalogue.Family)
SCENARIOS = {
    "monic trinomial": params_of(3, -5, 1),
    "scaled trinomial": params_of(3, -5, 2),
    "common factor": params_of(0, 4, 3),
    "difference of squares": params_of(6, -6, 1),
}


def _generate(rng: random.Random) -> dict:
    while True:
        root1 = rng.randint(-10, 10)
        root2 = rng.randint(-10, 10)
        # a·x² = 0 is its own factorisation, so step 1 would be free
        if root1 == 0 and root2 == 0:
            continue
        break
    return params_of(root1, root2, rng.randint(1, 3))


problem = Problem(
    id="quadratic_factor",
    type_id="quadratic_equation",
    name="Solve a quadratic by factorising  ax² + bx + c = 0",
    artifact_type="srs_card",
    problem_spec=_generate,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "param_key": "factored",
            "answer_form": "factorised",
            "marks_possible": 1,
        },
        {"kind": "set_equality", "marks_possible": 2},
    ],
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    engine = Engine(registry=InMemoryRegistry({problem.id: problem}))
    instance = engine.instantiate(problem.id, seed=42)
    p = instance.params
    r1, r2 = p["root1"], p["root2"]
    print(f"Question : {p['leading_coeff']}x² + {p['b']}x + {p['c']} = 0")
    print(f"Params   : {p}")
    print(f"Canonical: {instance.verifier.canonicals}")
    print()

    def show(label: str, factored, roots) -> None:
        attempt = SolutionAttempt(
            steps=[SubmittedStep(factored), SubmittedStep(frozenset(roots))]
        )
        r = instance.verifier.rate(attempt)
        per_step = " ".join(f"{s.marks_awarded}/{s.marks_possible}" for s in r.steps)
        print(f"{label}: {r.marks_awarded}/{r.marks_possible}  (steps {per_step})")

    show("All correct        ", p["factored"], {r1, r2})
    show("One root fumbled   ", p["factored"], {r1, r2 + 1})
    # the move the form gate exists to stop: hand back the question unchanged
    expanded = sympy.expand(p["factored"])
    show("Question copied back", expanded, {r1, r2})
