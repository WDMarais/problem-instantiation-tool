"""
A line and a product equation, stated in words — ``nonlinear_simultaneous_words``
(2025 November P1 1.2, 6 marks).

Printed: two sentences about x and y — x is k more (or less) than y, and n times
the product of x and y is d more (or less) than the square of x (or of y).
Asked: the values of x and y.

**The method.** Translate each sentence into an equation (x = y + k and
nxy = x² + d), substitute the first into the second, collect to a quadratic in y,
solve it, then each y gives its x from the first equation. The translating is the
new skill here: the algebra after it is the conic sibling's.

**The draw (backward, from the roots).** n from 2 to 6, k from ±1 to ±6, which
square (x or y), and one integer root y₁ from −5 to 5. Substituting gives
(n − 1)y² + βy + γ = 0 with β fixed by n and k (β = (n − 2)k for the square of
x, nk for the square of y), so the other root is y₂ = −β/(n − 1) − y₁, a
fraction with denominator dividing n − 1 about half the time, and
d = −(n − 1)y₁y₂ − k² (or −(n − 1)y₁y₂) is an integer automatically. Rejected:
a repeated root, |y₂| > 8, |d| > 60 (the sentence has to stay a sentence).
d = 0 ("equals the square") is kept at its natural rate. The source: x is the
sum of 2 and y; five times xy is 6 more than x²; (3; 1) and (−1/2; −5/2).

Engine-graded: the y-values (1) and the pairs (1), the memo's last two ticks.
Hand-marked: the two equations from the words, the substitution and the standard
form (4).

The method is also a model (``model``). Each sentence's subject is a given (x, and n
times xy) and the move is what the sentence says it equals: an equation has many true
forms, and "x = □" and "5xy = □" each have one.
"""

from __future__ import annotations

import random

import sympy

from content.steps import simultaneous
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x, _y = sympy.symbols("x y")
_NUMBER_WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


def _first_sentence(k: int, rng: random.Random) -> str:
    if k > 0:
        return rng.choice(
            (f"$x$ is the sum of {k} and $y$", f"$x$ is {k} more than $y$")
        )
    return f"$x$ is {-k} less than $y$"


def _second_sentence(n: int, d: int, square: str) -> str:
    head = f"{_NUMBER_WORDS[n]} times the product of $x$ and $y$"
    sq = f"the square of ${square}$"
    if d == 0:
        return f"{head} is equal to {sq}"
    return f"{head} is {abs(d)} {'more' if d > 0 else 'less'} than {sq}"


def _substituted(n: int, k: int, d: int, square: str) -> str:
    """n(y + k)y = (y + k)² + d as a memo writes it, before any expanding."""
    lin = f"(y {'+' if k > 0 else '-'} {abs(k)})"
    rhs = f"{lin}^{{2}}" if square == "x" else "y^{2}"
    if d:
        rhs += f" {'+' if d > 0 else '-'} {abs(d)}"
    return f"{n}{lin}y = {rhs}"


def _gen(rng: random.Random) -> dict:
    while True:
        n = rng.randint(2, 6)
        k = rng.choice([v for v in range(-6, 7) if v])
        square = rng.choice(("x", "y"))
        y1 = sympy.Integer(rng.randint(-5, 5))
        beta = (n - 2) * k if square == "x" else n * k
        y2 = sympy.Rational(-beta, n - 1) - y1
        if y2 == y1 or abs(y2) > 8:
            continue
        d = -(n - 1) * y1 * y2 - (k * k if square == "x" else 0)
        if abs(d) > 60:
            continue
        break

    d = int(d)
    sq_var = _x if square == "x" else _y
    second = sympy.Eq(n * _x * _y, sq_var**2 + d)
    y_quad = sympy.expand((n * _x * _y - sq_var**2 - d).subs(_x, _y + k))
    _, y_quad_primitive = sympy.Poly(y_quad, _y).primitive()  # memo divides out
    pairs = frozenset({(y + k, y) for y in (y1, y2)})
    return {
        "n": n,
        "k": k,
        "d": d,
        "square": square,
        "statement": (
            f"{_first_sentence(k, rng)}, and {_second_sentence(n, d, square)}"
        ),
        "line_latex": sympy.latex(sympy.Eq(_x, _y + k)),
        "product_latex": sympy.latex(second),
        "substituted_latex": _substituted(n, k, d, square),
        "quadratic_latex": sympy.latex(sympy.Eq(y_quad, 0)),
        "reduced_latex": sympy.latex(sympy.Eq(y_quad_primitive.as_expr(), 0)),
        "y_values": frozenset({y1, y2}),
        "solution_pairs": pairs,
    }


nonlinear_simultaneous_words = Problem(
    id="nonlinear_simultaneous_words",
    type_id="nonlinear_simultaneous",
    name="A line and a product equation stated in words, solved simultaneously",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "set_equality", "marks_possible": 1, "param_key": "y_values"},
        {"kind": "set_equality", "marks_possible": 1, "param_key": "solution_pairs"},
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 November P1",
        question="1.2",
        marks=6,  # two equations, substitution, standard form (hand); y, pairs
    ),
)


OPS = {
    k: simultaneous.OPS[k]
    for k in (
        "more_or_less",
        "put_in_sides",
        "expanded_sides",
        "one_side",
        "roots",
        "pairs",
    )
}


def _asks(r: dict) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name."""

    def move(op: str, inputs: dict, *results: str) -> Move:
        return Move(op, inputs, {n: r.get(n) for n in results})

    x_alone = {"isolate": "isolate"}
    moves = (
        move(
            "more_or_less",
            {"than": "y", "amount": "x_amount", "how": "x_how"},
            "sub",
        ),
        move(
            "more_or_less",
            {"than": "square", "amount": "product_amount", "how": "product_how"},
            "product_is",
        ),
        move(
            "put_in_sides",
            {"left": "product", "right": "product_is", "sub": "sub", **x_alone},
            "left_in_y",
            "right_in_y",
        ),
        move(
            "expanded_sides",
            {"left": "left_in_y", "right": "right_in_y", **x_alone},
            "left_terms",
            "right_terms",
        ),
        move(
            "one_side",
            {"left_terms": "left_terms", "right_terms": "right_terms", **x_alone},
            "quadratic",
        ),
        move("roots", {"quadratic": "quadratic", **x_alone}, "y_values"),
        move(
            "pairs", {"values": "y_values", "sub": "sub", **x_alone}, "solution_pairs"
        ),
    )
    return (Ask("solve", moves, answers=("y_values", "solution_pairs")),)


def _how(signed: int) -> str:
    if signed == 0:
        return simultaneous.EQUAL
    return simultaneous.MORE if signed > 0 else simultaneous.LESS


def model(params: dict) -> ProblemModel:
    """The two printed sentences as a problem model: x is ``x_amount`` more (or less)
    than y, and n times xy is ``product_amount`` more (or less) than, or equal to, the
    square of x or of y. Each sentence to an equation, the first into the second,
    multiplied out, one side, y, then x from the first."""
    n, k, d = params["n"], params["k"], params["d"]
    givens = {
        "y": _y,
        "x_amount": abs(k),
        "x_how": _how(k),
        "product": n * _x * _y,
        "square": (_x if params["square"] == "x" else _y) ** 2,
        "product_amount": abs(d),
        "product_how": _how(d),
        "isolate": "x",
    }
    pid = nonlinear_simultaneous_words.id
    blank = ProblemModel(pid, givens, _asks({}))
    return ProblemModel(pid, givens, _asks(replay(blank, OPS)))
