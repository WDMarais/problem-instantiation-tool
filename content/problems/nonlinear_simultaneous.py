"""
Q1 Algebra Extensions, archetype 4 — ``nonlinear_simultaneous``.

Solve the system  y = m·x + k  (linear)  and  y = x² + p·x + q  (parabola)
simultaneously. Equating the two right-hand sides collapses the system to a
single quadratic in x; its two roots are the x-coordinates, and each must be
back-substituted into the *linear* equation to recover its partner y. The
assessed skill — the one students lose marks on — is **presenting BOTH complete
(x, y) pairs**, correctly paired, not just the two x-values. So the answer is
decomposed into the two decisions a marker rewards:

  1. the **x-values** — roots of the equated quadratic
     (``set_equality``, 2 marks, partial credit), and
  2. the **solution pairs** — each x paired with its own y, both presented
     (``set_equality``, 2 marks, partial credit: one complete pair is half).

The pair is encoded as a tuple ``(x, y)``; ``set_equality`` compares these by
plain Python equality, so a pair scores only when *both* coordinates match — the
faithful "did you pair correctly?" test. This is the first archetype whose answer
element is a **compound value**, not a scalar (see memory
``project-quadratic-inequality-region-signal``).

**Construction (backward, so both pairs are clean integers).** Pick the two
integer x-roots x₁ < x₂ and a linear equation y = m·x + k; that fixes both
y-values. The parabola is then forced through both points: passing y = x²+p·x+q
through (xᵢ, yᵢ) gives p = m − (x₁+x₂) and q = y₁ − x₁² − p·x₁, both integers. The
slope m is drawn non-zero so the line is genuinely oblique (a horizontal line
would make the two y-values coincide and hide the pairing skill).
"""

from __future__ import annotations

import math
import random

import sympy

from content.steps import quadratics, simultaneous
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = {
    **{k: simultaneous.OPS[k] for k in ("equated", "roots", "pairs")},
    "standard_form": quadratics.OPS["standard_form"],
}
_x, _y = sympy.symbols("x y")


def _asks(r: dict) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name."""
    return (
        Ask(
            "solve",
            (
                Move(
                    "equated",
                    {"curve": "parabola", "line": "line"},
                    {"left": r.get("left"), "right": r.get("right")},
                ),
                Move(
                    "standard_form",
                    {"left": "left", "right": "right"},
                    {"quadratic": r.get("quadratic")},
                ),
                Move(
                    "roots",
                    {"quadratic": "quadratic", "isolate": "isolate"},
                    {"x_values": r.get("x_values")},
                ),
                Move(
                    "pairs",
                    {"values": "x_values", "sub": "line", "isolate": "isolate"},
                    {"solution_pairs": r.get("solution_pairs")},
                ),
            ),
            answers=("x_values", "solution_pairs"),
        ),
    )


def model(params: dict) -> ProblemModel:
    """The printed line and parabola (``nonlinear_simultaneous``) as a problem model.
    Both print with y alone, so y is the isolated letter from the start. The results
    are replayed from the givens, so the draw stores nothing for them."""
    givens = {
        "line": params["m"] * _x + params["k"],
        "parabola": _x**2 + params["p"] * _x + params["q"],
        "isolate": "y",
    }
    blank = ProblemModel("nonlinear_simultaneous", givens, _asks({}))
    return ProblemModel("nonlinear_simultaneous", givens, _asks(replay(blank, OPS)))


def _gen(rng: random.Random) -> dict:
    x1 = rng.randint(-5, 5)
    x2 = rng.randint(-5, 5)
    while x2 == x1:
        x2 = rng.randint(-5, 5)
    x1, x2 = sorted((x1, x2))

    m = rng.choice([-2, -1, 1, 2])  # non-zero: a genuinely oblique line
    k = rng.randint(-5, 5)

    y1 = m * x1 + k
    y2 = m * x2 + k

    # Force y = x² + p·x + q through both (xᵢ, yᵢ).
    p = m - (x1 + x2)
    q = y1 - x1**2 - p * x1

    line_expr = m * _x + k
    parabola_expr = _x**2 + p * _x + q

    return {
        "m": m,
        "k": k,
        "p": p,
        "q": q,
        "x_values": frozenset({x1, x2}),
        "solution_pairs": frozenset({(x1, y1), (x2, y2)}),
        "line_latex": sympy.latex(sympy.Eq(_y, line_expr)),
        "parabola_latex": sympy.latex(sympy.Eq(_y, parabola_expr)),
    }


nonlinear_simultaneous = Problem(
    id="nonlinear_simultaneous",
    type_id="nonlinear_simultaneous",
    name="Solve a linear–quadratic system (find both (x,y) pairs)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "set_equality", "marks_possible": 2, "param_key": "x_values"},
        {"kind": "set_equality", "marks_possible": 2, "param_key": "solution_pairs"},
    ],
    corpus_anchor=CorpusAnchor(
        paper="2024 Nov P1",
        question="1.2",
        # marks left unset: the paper's 5th mark is the substitution-setup method
        # line (equate the two RHS), which an answer-grading engine can't allocate
        # until Level-2 per-line marks land. We grade the four answer-values:
        # x-values (2) + complete pairs (2).
    ),
)


# ---------------------------------------------------------------------------
# 2. nonlinear_simultaneous_conic — the general second-degree partner
# ---------------------------------------------------------------------------
#
# The papers also pose the system as a line in ``ax + by = c`` against a
# second-degree equation carrying y² and xy terms — not a function of x at all,
# so "equate the two right-hand sides" is unavailable and the student must
# isolate one variable and substitute. The solution is then rational rather than
# integer (2024 Nov P1 1.2 has x = 7/2), which is a different *kind* of number
# and so a deliberate widening (asked and agreed 2026-09-25), not a range tweak.
#
# Construction. Walk the line from a chosen integer point P₁ = (x₁, y₁) in the
# direction (b, −a), which is parallel to ax + by = c. Writing P(t) = (x₁ + bt,
# y₁ − at) and substituting into A x² + B xy + C y² = D gives αt² + βt = 0 — the
# constant term vanishes because P₁ is on the conic by construction of D. So the
# second intersection is t = −β/α, *always rational*, with
#
#     α = A b² − B a b + C a²       β = 2A b x₁ + B(b y₁ − a x₁) − 2C a y₁
#
# α = 0 would mean the line is a component of the conic (every point on it a
# solution) or meets it once; β = 0 would mean P₁ is a double root. Both are
# rejected. Because a and b are both non-zero, t ≠ 0 moves *both* coordinates,
# so the two pairs never share an x or a y and the pairing skill survives.

_A_COEFFS = (1, 2)
_B_COEFFS = (-2, -1, 1, 2)  # non-zero: the xy term is the point
_C_COEFFS = (-2, -1, 1, 2)  # non-zero: the y² term is the point
_MAX_DENOM = 4  # a half or a quarter — what a paper prints
_MAX_COORD = 8
_MAX_CONST = 60


def _isolated(a: int, b: int, c: int) -> tuple[sympy.Symbol, sympy.Expr]:
    """The variable to eliminate and what it equals, fraction-free.

    One of a, |b| is 1 by construction, so exactly one of these substitutions has
    integer coefficients — the one a memo would write."""
    if abs(b) == 1:
        return _y, sympy.expand(sympy.sympify(c - a * _x) / b)
    return _x, sympy.sympify(c - b * _y)


def _reduced(expr: sympy.Expr, var: sympy.Symbol, sub: sympy.Expr) -> sympy.Expr:
    """``expr`` after the substitution, divided through by its common factor and
    signed so the square term leads positive — the quadratic a memo writes down."""
    poly = sympy.Poly(sympy.expand(expr.subs(var, sub)))
    _, prim = poly.primitive()
    if prim.LC() < 0:
        prim = -prim
    return prim.as_expr()


CONIC_OPS = {
    k: simultaneous.OPS[k]
    for k in (
        "made_subject",
        "put_in",
        "expanded",
        "one_side",
        "roots",
        "pairs",
        "coordinates",
    )
}


def _conic_asks(r: dict) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name."""
    return (
        Ask(
            "solve",
            (
                Move(
                    "made_subject",
                    {"a": "a", "b": "b", "c": "c", "isolate": "isolate"},
                    {"sub": r.get("sub")},
                ),
                Move(
                    "put_in",
                    {"expression": "conic", "sub": "sub", "isolate": "isolate"},
                    {"in_one_letter": r.get("in_one_letter")},
                ),
                Move(
                    "expanded",
                    {
                        "left": "in_one_letter",
                        "right": "constant",
                        "isolate": "isolate",
                    },
                    {
                        "left_terms": r.get("left_terms"),
                        "right_terms": r.get("right_terms"),
                    },
                ),
                Move(
                    "one_side",
                    {
                        "left_terms": "left_terms",
                        "right_terms": "right_terms",
                        "isolate": "isolate",
                    },
                    {"quadratic": r.get("quadratic")},
                ),
                Move(
                    "roots",
                    {"quadratic": "quadratic", "isolate": "isolate"},
                    {"values": r.get("values")},
                ),
                Move(
                    "pairs",
                    {"values": "values", "sub": "sub", "isolate": "isolate"},
                    {"solution_pairs": r.get("solution_pairs")},
                ),
                Move(
                    "coordinates",
                    {"solution_pairs": "solution_pairs"},
                    {"x_values": r.get("x_values"), "y_values": r.get("y_values")},
                ),
            ),
            answers=("x_values", "solution_pairs"),
        ),
    )


def conic_model(params: dict) -> ProblemModel:
    """The printed line and second-degree equation (``nonlinear_simultaneous_conic``)
    as a problem model. The letter to isolate is the memo's, the one that leaves no
    fractions; the results are replayed from the givens."""
    a, b, c = params["a"], params["b"], params["c"]
    givens = {
        "a": a,
        "b": b,
        "c": c,
        "conic": params["A"] * _x**2 + params["B"] * _x * _y + params["C"] * _y**2,
        "constant": params["D"],
        "isolate": _isolated(a, b, c)[0].name,
    }
    pid = "nonlinear_simultaneous_conic"
    blank = ProblemModel(pid, givens, _conic_asks({}))
    return ProblemModel(pid, givens, _conic_asks(replay(blank, CONIC_OPS)))


def _gen_conic(rng: random.Random) -> dict:
    # Decide up front whether this instance's second solution is a fraction.
    # Both are the same chain — the papers pose it both ways — but a fraction
    # turns up in only about a third of free draws, and the fraction is the
    # harder mark, so it is asked for rather than waited for.
    want_integer = rng.random() < 0.5
    while True:
        x1, y1 = rng.randint(-4, 4), rng.randint(-4, 4)
        a = rng.choice((1, 2, 3))
        b = rng.choice((-3, -2, -1, 1, 2, 3))
        if math.gcd(a, abs(b)) != 1 or (a != 1 and abs(b) != 1):
            continue  # keep the substitution fraction-free
        cA, cB, cC = rng.choice(_A_COEFFS), rng.choice(_B_COEFFS), rng.choice(_C_COEFFS)
        if math.gcd(math.gcd(cA, abs(cB)), abs(cC)) != 1:
            continue  # don't print a conic with a common factor

        alpha = cA * b * b - cB * a * b + cC * a * a
        beta = 2 * cA * b * x1 + cB * (b * y1 - a * x1) - 2 * cC * a * y1
        if alpha == 0 or beta == 0:
            continue
        t = sympy.Rational(-beta, alpha)
        x2, y2 = x1 + b * t, y1 - a * t

        c = a * x1 + b * y1
        d = cA * x1**2 + cB * x1 * y1 + cC * y1**2
        if c == 0 or d == 0:
            continue
        if max(x2.q, y2.q) > _MAX_DENOM:
            continue
        if max(abs(x2), abs(y2)) > _MAX_COORD or abs(d) > _MAX_CONST:
            continue
        if (x2.q == 1 and y2.q == 1) is not want_integer:
            continue

        p1 = (sympy.Integer(x1), sympy.Integer(y1))
        p2 = (x2, y2)
        var, sub = _isolated(a, b, c)
        return {
            "a": a,
            "b": b,
            "c": c,
            "A": cA,
            "B": cB,
            "C": cC,
            "D": d,
            "x_values": frozenset({p1[0], p2[0]}),
            "solution_pairs": frozenset({p1, p2}),
            "line_latex": sympy.latex(sympy.Eq(a * _x + b * _y, c)),
            "conic_latex": sympy.latex(
                sympy.Eq(cA * _x**2 + cB * _x * _y + cC * _y**2, d)
            ),
            "isolate_latex": sympy.latex(sympy.Eq(var, sympy.expand(sub))),
            "quadratic_latex": sympy.latex(
                sympy.Eq(
                    _reduced(cA * _x**2 + cB * _x * _y + cC * _y**2 - d, var, sub), 0
                )
            ),
            "variant": f"nls_conic:{a}:{b}:{c}:{cA}:{cB}:{cC}:{d}",
        }


nonlinear_simultaneous_conic = Problem(
    id="nonlinear_simultaneous_conic",
    type_id="nonlinear_simultaneous",
    name="Solve a line against a general second-degree equation",
    artifact_type="practice",
    problem_spec=_gen_conic,
    verifier_spec=[
        {"kind": "set_equality", "marks_possible": 2, "param_key": "x_values"},
        {"kind": "set_equality", "marks_possible": 2, "param_key": "solution_pairs"},
    ],
    corpus_anchor=CorpusAnchor(
        paper="2024 Nov P1",
        question="1.2",
        marks=5,
        # The 5th is the isolate-and-substitute method line, marked by hand — the
        # same split the integer sibling documents above.
    ),
)


if __name__ == "__main__":
    from content.problems._demo import show_rating
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    engine = Engine(
        registry=InMemoryRegistry({nonlinear_simultaneous.id: nonlinear_simultaneous})
    )

    for seed in (1, 4, 9):
        inst = engine.instantiate(nonlinear_simultaneous.id, seed=seed)
        p = inst.params
        print(f"=== seed {seed} ===")
        print(f"  Solve  : {p['line_latex']}   and   {p['parabola_latex']}")
        print(f"  x-values: {sorted(p['x_values'])}")
        print(f"  Pairs   : {sorted(p['solution_pairs'])}")
        show_rating("Both pairs correct  ", inst, p["x_values"], p["solution_pairs"])
        # found the x's but never computed y (a common lost-mark path):
        show_rating("x-values only, no y ", inst, p["x_values"], p["x_values"])
        # one complete pair only:
        one_pair = frozenset({min(p["solution_pairs"])})
        show_rating("One pair only       ", inst, p["x_values"], one_pair)
