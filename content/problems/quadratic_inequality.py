"""
Q1 Algebra Extensions, archetype 1 — ``quadratic_inequality``.

Solve  a·x² + b·x + c  {<, ≤, >, ≥} 0.  The assessed skill is NOT the algebra of
finding the roots (that is ``quadratic_roots``, already built) — it is the
**sign analysis** that turns two critical values into a region. So the answer is
decomposed into the two decisions a marker actually rewards:

  1. the **critical values** — the roots of a·x² + b·x + c = 0
     (``set_equality``, 2 marks, partial credit: one root right is half the skill), and
  2. the **solution set** — a bounded interval ("between" the critical values) or
     a union of two rays ("outside" them), with endpoint openness fixed by ≤/≥
     vs </> (``set_solution``, 1 mark).

Two distinct sub-skills, two verifier steps, 3 marks total — matching the DBE
Q1.1.x quadratic-inequality item.

**Now grading the real set (was a categorical proxy).** The honest answer is a
solution *set* — an ``Interval`` or a ``Union`` of them. ``symbolic_equality``
mis-handles SymPy ``Set`` objects (``simplify(Interval(2,3) - Interval(2,3))`` is
``EmptySet``, and ``EmptySet == 0`` is ``False`` → a false negative on a *correct*
answer), so this used to grade a categorical ``region`` label ("between"/"outside")
as a stand-in. The ``set_solution`` kind now compares the actual set by mutual
subset, so the student submits the real interval and endpoint openness is graded.
``region``/``solution_latex`` are retained purely for the rendered memo. See
memory ``project-set-solution-verifier-backlog`` and
``project-quadratic-inequality-region-signal``.

**The sign-analysis guard — the whole point of the family.** The region does not
follow from the critical values alone: it flips with both the inequality
direction *and* the sign of ``a``. A downward parabola (a < 0) that is "> 0"
holds *between* its roots, not outside. That flip is where students lose the
mark, so the generator draws a < 0 as often as a > 0 to exercise it.
"""

from __future__ import annotations

import math
import random

import sympy

from content.steps import quadratics
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = quadratics.OPS
_x = sympy.Symbol("x")

# direction → (LaTeX relation symbol, wants the polynomial positive?)
_DIRECTIONS = {
    "<": (r"<", False),
    "<=": (r"\le", False),
    ">": (r">", True),
    ">=": (r"\ge", True),
}

# direction → the relation's name in the model
_RELATIONS = {"<": "lt", "<=": "le", ">": "gt", ">=": "ge"}


def _asks(r: dict) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name."""
    return (
        Ask(
            "solve",
            (
                Move(
                    "factorised",
                    {"quadratic": "quadratic"},
                    {"constant": r.get("constant"), "factors": r.get("factors")},
                ),
                Move(
                    "critical_values",
                    {"factors": "factors"},
                    {"critical_values": r.get("critical_values")},
                ),
                Move(
                    "where_holds",
                    {
                        "quadratic": "quadratic",
                        "critical": "critical_values",
                        "relation": "relation",
                    },
                    {"solution_set": r.get("solution_set")},
                ),
            ),
            answers=("critical_values", "solution_set"),
        ),
    )


def _replayed(problem_id: str, params: dict) -> ProblemModel:
    """The printed inequality as a problem model: factors, critical values, then the
    sign analysis. It starts from the "against 0" form (the ``standard`` display); the
    results are replayed from the givens, so the draw stores nothing for them."""
    a, b, c = params["a"], params["b"], params["c"]
    givens = {
        "quadratic": a * _x**2 + b * _x + c,
        "relation": _RELATIONS[params["direction"]],
    }
    blank = ProblemModel(problem_id, givens, _asks({}))
    return ProblemModel(problem_id, givens, _asks(replay(blank, OPS)))


def model(params: dict) -> ProblemModel:
    """``quadratic_inequality``: whole critical values."""
    return _replayed("quadratic_inequality", params)


def rational_model(params: dict) -> ProblemModel:
    """``quadratic_inequality_rational``: the same moves, the factors not monic."""
    return _replayed("quadratic_inequality_rational", params)


def _tex(v) -> str:
    """An integer prints as itself; a Rational as \\frac{p}{q}."""
    return sympy.latex(sympy.nsimplify(v))


def _gen(rng: random.Random) -> dict:
    # Distinct integer critical values: two *different* real roots is the scope
    # this archetype teaches (a double root / no-real-root is a separate skill).
    r1 = rng.randint(-8, 8)
    r2 = rng.randint(-8, 8)
    while r2 == r1:
        r2 = rng.randint(-8, 8)
    lo, hi = sorted((r1, r2))

    a = rng.choice([-2, -1, 1, 2])
    return _assemble(rng, a * (_x - lo) * (_x - hi), lo, hi)


def _assemble(rng: random.Random, factored: sympy.Expr, lo, hi) -> dict:
    """Everything after the critical values: the direction, the sign analysis, the
    solution set and the rearranged display. ``factored`` is the quadratic as a
    product; lo < hi are its roots (integers or Rationals)."""
    direction = rng.choice(list(_DIRECTIONS))
    rel_latex, wants_positive = _DIRECTIONS[direction]

    expr = sympy.expand(factored)
    a = int(expr.coeff(_x, 2))
    b = int(expr.coeff(_x, 1))
    c = int(expr.coeff(_x, 0))

    # Sign analysis. A parabola is positive OUTSIDE its roots when it opens up
    # (a > 0) and positive BETWEEN them when it opens down (a < 0). So the sought
    # region is "outside" exactly when the wanted sign matches the opening.
    region = "outside" if (wants_positive == (a > 0)) else "between"
    closed = direction in ("<=", ">=")

    if region == "between":
        rel = r"\le" if closed else "<"
        solution_latex = rf"{_tex(lo)} {rel} x {rel} {_tex(hi)}"
        # the true solution set — a bounded interval, endpoints closed iff ≤/≥
        solution_set = sympy.Interval(
            lo, hi, left_open=not closed, right_open=not closed
        )
    else:  # outside: two rays
        left = r"\le" if closed else "<"
        right = r"\ge" if closed else ">"
        solution_latex = rf"x {left} {_tex(lo)} \;\text{{ or }}\; x {right} {_tex(hi)}"
        # the true solution set — a union of two rays (±∞ ends always open)
        solution_set = sympy.Union(
            sympy.Interval(-sympy.oo, lo, left_open=True, right_open=not closed),
            sympy.Interval(hi, sympy.oo, left_open=not closed, right_open=True),
        )

    # The same inequality with terms on the right, for papers that print it that
    # way (collecting is then a mark of its own). Drawn *after* everything else so
    # the stream that fixes a, lo, hi and the direction is untouched and every seed
    # keeps the numbers it already had. b and c are never both 0 (distinct roots).
    if b == 0:
        moves = "const"
    elif c == 0:
        moves = "linear"
    else:
        moves = rng.choice(("linear", "const", "both"))
    moved = {"linear": b * _x, "const": sympy.Integer(c), "both": b * _x + c}[moves]
    rearrange_latex = rf"{sympy.latex(expr - moved)} {rel_latex} {sympy.latex(-moved)}"

    return {
        "a": a,
        "b": b,
        "c": c,
        "root1": lo,
        "root2": hi,
        "critical_values": frozenset({lo, hi}),
        "direction": direction,
        "polynomial_latex": rf"{sympy.latex(expr)} {rel_latex} 0",
        "rearrange_latex": rearrange_latex,
        "region": region,
        "closed": closed,
        "solution_latex": solution_latex,
        "solution_set": solution_set,
    }


quadratic_inequality = Problem(
    id="quadratic_inequality",
    type_id="quadratic_inequality",
    name="Solve a quadratic inequality  ax² + bx + c ⧠ 0  (critical values + region)",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "set_equality", "marks_possible": 2, "param_key": "critical_values"},
        {"kind": "set_solution", "marks_possible": 1, "param_key": "solution_set"},
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 May/June P1",
        question="1.1.4",
        marks=3,  # critical values (2) + sign-analysis region (1)
    ),
)


# ── the p/q-roots variant ──────────────────────────────────────────────────────
#
# Critical values p/q: the quadratic factorises over the integers but is not monic
# beyond a common factor, so the item asks for the non-monic factorising move
# ((px − q)(rx − s), splitting the middle term) before the sign analysis. Built
# for 2025 Nov P1 1.1.3 (8x² > 2x → 2x(4x − 1) > 0, critical values 0 and 1/4).
# A sibling problem rather than a change to ``quadratic_inequality``, so the
# served slots keep their draws (docs/range-audit/quadratics.md, step 1).
#
# Ranges and why:
#   denominator d ∈ 1..5 per root, at least one d > 1 — d > 1 is the point of the
#     variant; up to 5 keeps the leading coefficient (k·d₁·d₂ ≤ 50) small enough
#     that factorising by inspection stays the efficient route. Where it doesn't,
#     the formula is the better tool, and that is a separate item (audit step 3).
#   numerator n ∈ −8..8, coprime to d — so |critical value| ≤ 8, the integer
#     sibling's band; a root of 0 (n = 0, d = 1) at its natural rate, which gives
#     the source's common-factor shape 2x(4x − 1).
#   common factor k ∈ {±1, ±2} — the sibling's a: k < 0 half the time for the
#     sign-analysis flip; ±2 makes "take out the common factor" a step.


def _draw_root(rng: random.Random) -> sympy.Rational:
    while True:
        d = rng.randint(1, 5)
        n = rng.randint(-8, 8)
        if math.gcd(n, d) == 1 or (n == 0 and d == 1):
            return sympy.Rational(n, d)


def _factor_latex(k: int, roots: list[sympy.Rational]) -> str:
    """k(d₁x − n₁)(d₂x − n₂), a root of 0 printed as a bare x in front."""
    roots = sorted(roots, key=lambda r: r != 0)  # x before the brackets
    parts = []
    for r in roots:
        n, d = r.p, r.q
        if n == 0:
            parts.append("x")
        else:
            dx = "x" if d == 1 else f"{d}x"
            parts.append(f"({dx} {'-' if n > 0 else '+'} {abs(n)})")
    lead = {1: "", -1: "-"}.get(k, str(k))
    return lead + "".join(parts)


def _gen_rational(rng: random.Random) -> dict:
    while True:
        r1, r2 = _draw_root(rng), _draw_root(rng)
        if r1 != r2 and (r1.q > 1 or r2.q > 1):
            break
    k = rng.choice([-2, -1, 1, 2])
    lo, hi = sorted((r1, r2))
    factored = k * (lo.q * _x - lo.p) * (hi.q * _x - hi.p)
    params = _assemble(rng, factored, lo, hi)
    rel_latex = _DIRECTIONS[params["direction"]][0]
    params["factored_latex"] = rf"{_factor_latex(k, [lo, hi])} {rel_latex} 0"
    return params


quadratic_inequality_rational = Problem(
    id="quadratic_inequality_rational",
    type_id="quadratic_inequality",
    name="Solve a quadratic inequality with fractional critical values "
    "(non-monic factorising + region)",
    artifact_type="practice",
    problem_spec=_gen_rational,
    verifier_spec=[
        {"kind": "set_equality", "marks_possible": 2, "param_key": "critical_values"},
        {"kind": "set_solution", "marks_possible": 1, "param_key": "solution_set"},
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 Nov P1",
        question="1.1.3",
        marks=4,  # collecting + factorising (hand), critical values (2), region (1)
    ),
)


if __name__ == "__main__":
    from content.problems._demo import show_rating
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    engine = Engine(
        registry=InMemoryRegistry({quadratic_inequality.id: quadratic_inequality})
    )

    for seed in (1, 7, 13):
        inst = engine.instantiate(quadratic_inequality.id, seed=seed)
        p = inst.params
        print(f"=== seed {seed} ===")
        print(f"  Solve    : {p['polynomial_latex']}")
        print(f"  Criticals: {sorted(p['critical_values'])}   Region: {p['region']}")
        print(f"  Solution : {p['solution_latex']}")
        sol = p["solution_set"]
        wrong_sol = sympy.Interval(p["root1"] - 5, p["root2"] + 5)
        show_rating("Fully correct       ", inst, p["critical_values"], sol)
        show_rating("One critical value  ", inst, frozenset({p["root1"]}), sol)
        show_rating("Right roots, set  ✗ ", inst, p["critical_values"], wrong_sol)
        show_rating("All wrong           ", inst, frozenset({99, 100}), wrong_sol)
