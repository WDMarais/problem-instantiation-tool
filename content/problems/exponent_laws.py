"""
Reference example: exponent laws — two question variants.

Design decisions demonstrated:

- exponent_variable_simplify: The "simplify to a constant" form where both
  numerator terms and the denominator share the same base raised to a linear
  expression in n.

  Parametric structure:

      (k · b^(p·n+a) − m · b^(p·n+c)) / b^(p·n+d)

  where a > c ≥ d ≥ 0, b ∈ {2,3,5,7}, p ∈ {1,2}. Factor b^(p·n+c) from
  the numerator; this cancels with b^(p·n+d) in the denominator, leaving
  the constant  b^(c−d) · (k·b^(a−c) − m).

  When p=2, the denominator can be written (b²)^n · b^d — e.g. 49^n · b^d
  when b=7 — matching the SA exam convention. `denom_base = b**p` is stored
  so a template can render this notation.

  The answer is always a positive integer ≤ 100. k·b^(a−c) > m is enforced
  so the numerator factor is positive.

- exponent_algebraic_simplify: The "negative fractional exponent + product
  minus a power" form. Structure:

      (C^k · x^(k·a))^(−1/k) · B · x^(−a) − x^(−2a)

  Expanding: (C^k)^(−1/k) · x^(−a) · B · x^(−a) − x^(−2a)
           = C^(−1) · B · x^(−2a) − x^(−2a)
           = (B/C − 1) · x^(−2a)

  Parametrized by choosing B = C·(1+t) for integer t ≥ 0, so the answer
  coefficient is exactly t. When t=0, the answer is 0; when t=1 the
  coefficient is 1 and is omitted in standard notation.

  k ∈ {2,3} (square / cube root). x is treated as positive to avoid
  absolute values when simplifying even roots.

  symbolic_equality is used for both problems. For the variable form, the
  canonical is a SymPy Integer; for the algebraic form it is a SymPy
  expression in x (possibly 0).

- Each has a model (``variable_simplify_model``, ``algebraic_simplify_model``) that
  starts from the printed expression, not from the draw, one move per memo line. A
  move's result is a number or an exponent, never the rewritten expression, which
  equals the line above it.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import exponents
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = exponents.OPS

_x = sympy.Symbol("x", positive=True)

_BASES = [2, 3, 5, 7]


# ---------------------------------------------------------------------------
# 1. exponent_variable_simplify
#    (k · b^(p·n+a) − m · b^(p·n+c)) / b^(p·n+d)  →  integer
# ---------------------------------------------------------------------------


def variable_simplify_params(b, p, k, m, a, c, d) -> dict:
    """(k·b^(pn+a) − m·b^(pn+c)) / ((b^p)^n · b^d) and its value."""
    return {
        "base": b,
        "p": p,
        "k": k,
        "m": m,
        "a": a,
        "c": c,
        "d": d,
        "denom_base": b**p,  # (b^p)^n form for template display
        "answer": sympy.Integer(b ** (c - d) * (k * b ** (a - c) - m)),
    }


# one draw per run of moves the model can have (content.model_catalogue.Family)
VARIABLE_SIMPLIFY_SCENARIOS = {
    "denominator to write as one power": variable_simplify_params(3, 2, 2, 1, 2, 1, 1),
    "denominator b^n as printed": variable_simplify_params(2, 1, 3, 3, 2, 1, 0),
}


def _gen_variable_simplify(rng: random.Random) -> dict:
    while True:
        b = rng.choice(_BASES)
        p = rng.choice([1, 2])

        # Offsets satisfy a > c >= d >= 0
        d = rng.randint(0, 1)
        c = rng.randint(d, d + 2)
        delta = rng.randint(1, 2)  # a - c
        a = c + delta

        k = rng.randint(1, 4)
        inner = k * (b**delta)  # k · b^(a−c)

        # m must be < inner so the numerator factor is positive
        if inner <= 1:
            continue
        m = rng.randint(1, inner - 1)

        answer_val = (b ** (c - d)) * (inner - m)

        # Keep answer small and non-trivial
        if not (2 <= answer_val <= 100):
            continue

        return variable_simplify_params(b, p, k, m, a, c, d)


def _solved(problem_id: str, givens: dict, moves) -> ProblemModel:
    """The one ask with ``moves(r)`` as its method, each result the ops' own worked
    forwards from the givens."""

    def built(r) -> ProblemModel:
        ask = Ask("simplify", moves(r), answers=("answer",))
        return ProblemModel(problem_id, givens, (ask,))

    return built(replay(built(defaultdict(lambda: None)), OPS))


def variable_simplify_model(params: dict) -> ProblemModel:
    """(k·b^hi − m·b^lo) / ((b^p)^n · b^d) as a problem model: the numerator's
    numbers and exponents (hi and lo in n), the denominator's base and d, one ask.

    With p = 1 and d = 0 the denominator is printed as b^n, one power already, so
    its exponent is a given and the move that would write it is left out."""
    p, d = params["p"], params["d"]
    n = exponents.N
    givens = {name: params[name] for name in ("base", "k", "m")}
    givens |= {"hi": p * n + params["a"], "lo": p * n + params["c"]}
    as_printed = p == 1 and d == 0
    if as_printed:
        givens["bottom"] = n
    else:
        givens |= {"denom_base": params["denom_base"], "d": d}

    def moves(r) -> tuple[Move, ...]:
        one_power = (
            ()
            if as_printed
            else (
                Move(
                    "one_power",
                    {"power_base": "denom_base", "base": "base", "offset": "d"},
                    {"bottom": r["bottom"]},
                ),
            )
        )
        return (
            Move(
                "weighted_bracket",
                {"base": "base", "k": "k", "hi": "hi", "m": "m", "lo": "lo"},
                {"bracket": r["bracket"]},
            ),
            *one_power,
            Move(
                "quotient",
                {"base": "base", "top": "lo", "bottom": "bottom"},
                {"power": r["power"]},
            ),
            Move("times", {"a": "power", "b": "bracket"}, {"answer": r["answer"]}),
        )

    return _solved("exponent_variable_simplify", givens, moves)


exponent_variable_simplify = Problem(
    id="exponent_variable_simplify",
    type_id="exponent_laws",
    name="Simplify an exponential expression with a variable exponent",
    artifact_type="practice",
    problem_spec=_gen_variable_simplify,
    verifier_spec={"kind": "symbolic_equality", "marks_possible": 1, "pad": "number"},
)


# ---------------------------------------------------------------------------
# 2. exponent_algebraic_simplify
#    (C^k · x^(k·a))^(−1/k) · B · x^(−a) − x^(−2a)  →  t · x^(−2a)
# ---------------------------------------------------------------------------


def _gen_algebraic_simplify(rng: random.Random) -> dict:
    while True:
        k = rng.choice([2, 3])  # square or cube root
        C = rng.choice([2, 3, 4])
        a = rng.choice([2, 3, 4, 6])

        if k * a > 12:  # keep displayed exponents readable
            continue

        t = rng.randint(0, 3)  # answer coefficient; 0 → answer is 0
        B = C * (1 + t)

        answer_expr = sympy.Integer(t) * _x ** sympy.Integer(-2 * a)

        return {
            "C": C,
            "Ck": C**k,  # displayed as the coefficient: (Ck · x^ka)^(−1/k)
            "k": k,
            "a": a,
            "ka": k * a,
            "B": B,
            "t": t,
            "answer": answer_expr,
        }


def algebraic_simplify_model(params: dict) -> ProblemModel:
    """(c·x^i)^(−1/k) · B·x^j − x^l as a problem model: the printed numbers and
    indices, one ask."""
    givens = {
        "c": params["Ck"],
        "i": params["ka"],
        "root": sympy.Rational(-1, params["k"]),
        "by": params["B"],
        "j": -params["a"],
        "l": -2 * params["a"],
    }

    def moves(r) -> tuple[Move, ...]:
        return (
            Move(
                "monomial_power",
                {"coef": "c", "index": "i", "power": "root"},
                {"root_coef": r["root_coef"], "root_index": r["root_index"]},
            ),
            Move(
                "monomial_product",
                {
                    "coef": "root_coef",
                    "index": "root_index",
                    "by_coef": "by",
                    "by_index": "j",
                },
                {
                    "product_coef": r["product_coef"],
                    "product_index": r["product_index"],
                },
            ),
            Move(
                "less_a_power",
                {"coef": "product_coef", "index": "product_index", "less_index": "l"},
                {"answer": r["answer"]},
            ),
        )

    return _solved("exponent_algebraic_simplify", givens, moves)


exponent_algebraic_simplify = Problem(
    id="exponent_algebraic_simplify",
    type_id="exponent_laws",
    name="Simplify an expression with a negative fractional exponent",
    artifact_type="practice",
    problem_spec=_gen_algebraic_simplify,
    verifier_spec={
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "pad": "expression",
    },
)


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    from content.problems._demo import show_rating
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    all_problems = {
        p.id: p for p in [exponent_variable_simplify, exponent_algebraic_simplify]
    }
    engine = Engine(registry=InMemoryRegistry(all_problems))

    # --- exponent_variable_simplify ---
    print("=== exponent_variable_simplify ===")
    inst = engine.instantiate(exponent_variable_simplify.id, seed=42)
    p = inst.params
    # Display as: (k·b^(pn+a) − m·b^(pn+c)) / (denom_base)^n · b^d
    print(
        f"  ({p['k']}·{p['base']}^({p['p']}n+{p['a']})"
        f" − {p['m']}·{p['base']}^({p['p']}n+{p['c']}))"
        f" / ({p['denom_base']}^n · {p['base']}^{p['d']})"
    )
    print(f"  Canonical: {inst.verifier.canonicals[0]}")
    ans = int(inst.verifier.canonicals[0])
    show_rating("Correct answer              ", inst, ans)
    show_rating("Off by one                  ", inst, ans + 1)
    show_rating("Equivalent SymPy expression ", inst, sympy.Integer(ans))

    print()

    # --- exponent_algebraic_simplify (exam-like: t=0, answer=0) ---
    print("=== exponent_algebraic_simplify (exam replica: seed for t=0) ===")
    # Seed 1 gives the t=0 (answer=0) variant; adjust if needed
    for seed in range(1, 20):
        inst = engine.instantiate(exponent_algebraic_simplify.id, seed=seed)
        if inst.params["t"] == 0:
            break
    p = inst.params
    print(
        f"  ({p['Ck']}x^{p['ka']})^(−1/{p['k']})"
        f" × {p['B']}x^(−{p['a']}) − x^(−{2 * p['a']})"
    )
    print(f"  Canonical: {inst.verifier.canonicals[0]}")
    show_rating("Answer 0 (correct)          ", inst, 0)
    show_rating("Answer x^(-8) (wrong)       ", inst, _x ** (-2 * p["a"]))

    print()

    # --- exponent_algebraic_simplify (non-zero answer) ---
    print("=== exponent_algebraic_simplify (non-zero answer) ===")
    for seed in range(1, 30):
        inst = engine.instantiate(exponent_algebraic_simplify.id, seed=seed)
        if inst.params["t"] >= 1:
            break
    p = inst.params
    print(
        f"  ({p['Ck']}x^{p['ka']})^(−1/{p['k']})"
        f" × {p['B']}x^(−{p['a']}) − x^(−{2 * p['a']})"
    )
    print(f"  Canonical: {inst.verifier.canonicals[0]}")
    canonical = inst.verifier.canonicals[0]
    show_rating("Correct answer              ", inst, canonical)
    show_rating(
        "Coefficient off by one      ", inst, (p["t"] + 1) * _x ** (-2 * p["a"])
    )
