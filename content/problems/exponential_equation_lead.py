"""
A non-monic exponential quadratic — ``exponential_equation_lead`` (2025 November P1
1.1.4, 4 marks).

Printed: a·k^(2x) + b·k^x + c = 0 with a ≠ 1. Asked: solve for x.

**The method.** Let u = k^x (u > 0): a·u² + b·u + c = 0 factorises as
(k^e·u ∓ 1)(u − n) = 0, so one candidate u is a unit fraction ±1/k^e and the other
an integer. Reject any u ≤ 0 (k^x is positive), then write each kept u as a power
of k: 1/k^e = k^(−e) gives a negative x, which the monic sibling never reaches.

A sibling of ``exponential_equation`` (served; coefficient 1 and x ≥ 0) rather
than a mode of it, so the served papers' draws stay as they are. Same three
graded decisions, same marks: the candidate u-values (2), the valid ones (1),
the x-roots (1).

**The draw.** k from {2, 3, 5}. The fractional root ±1/k^e, e = 1 (or 2 when
k^e ≤ 9), is positive three times in four. The integer root is a power k^m
(m = 0 to 3, k^m ≤ 27) or a non-positive n from −5 to 0 (rejected; n = 0 means
no constant term), drawn 60/40. Both roots non-positive is rejected: the
equation has no solution, a different ask. The leading coefficient is k^e, so
the trinomial factorises by inspection; |a·n| ≤ 125 keeps it that way. The
source: 2·2^(2x) − 9·2^x + 4 = 0, u = 1/2 or 4, x = −1 or 2.

Both-valid draws have one x negative and one non-negative; a rejected fraction
leaves only the integer's x; a rejected integer leaves only the negative x. So
neither "reject the smaller root" nor "x is never negative" passes.

**The method as a model** (``model``) starts from the printed equation, not from the
draw: the quadratic in u, its roots, the positive ones, and x from each. The memo's
factorised line and its roots are one move, since the formula gives them as well.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import exponents
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = exponents.OPS

_BASES = (2, 3, 5)


def _fmt(terms: list[tuple[int, str]], dot: bool = True) -> str:
    """Signed terms (coefficient, factor) as LaTeX; \\cdot between a number and a
    power of a digit, so 2 · 2^{2x} never reads as 22^{2x}."""
    sep = r" \cdot " if dot else ""
    out = ""
    for coef, factor in terms:
        if coef == 0:
            continue
        mag = abs(coef)
        body = (factor if mag == 1 else rf"{mag}{sep}{factor}") if factor else str(mag)
        if not out:
            out = f"-{body}" if coef < 0 else body
        else:
            out += f" {'-' if coef < 0 else '+'} {body}"
    return out


def _gen(rng: random.Random) -> dict:
    while True:
        k = rng.choice(_BASES)
        e = rng.choice([1, 2]) if k**2 <= 9 else 1
        frac_sign = 1 if rng.random() < 0.75 else -1
        frac = sympy.Rational(frac_sign, k**e)
        if rng.random() < 0.6:
            m = rng.randint(0, 3)
            if k**m > 27:
                continue
            whole = sympy.Integer(k**m)
        else:
            m = None
            whole = sympy.Integer(rng.randint(-5, 0))
        if frac < 0 and whole <= 0:
            continue  # nothing survives the u > 0 guard
        a = k**e
        if abs(a * whole) > 125:
            continue
        break

    u = sympy.Symbol("u")
    quad = sympy.expand(a * (u - frac) * (u - whole))
    b, c = int(quad.coeff(u, 1)), int(quad.coeff(u, 0))
    cands = frozenset({frac, whole})
    valid = frozenset(v for v in cands if v > 0)
    x_roots = frozenset(
        ({-e} if frac > 0 else set()) | ({m} if m is not None else set())
    )
    equation_latex = _fmt([(a, f"{k}^{{2x}}"), (b, f"{k}^{{x}}"), (c, "")]) + " = 0"
    return {
        "base": k,
        "a_coef": a,
        "b_coef": b,
        "c_coef": c,
        "frac_exponent": e,
        "candidate_u": cands,
        "valid_u": valid,
        "rejected_u": cands - valid,
        "x_roots": x_roots,
        "equation_latex": equation_latex,
        "quadratic_latex": _fmt([(a, "u^2"), (b, "u"), (c, "")], dot=False) + " = 0",
    }


def _asks(r) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name (``None`` while
    ``model`` replays them)."""
    return (
        Ask(
            "solve",
            (
                Move(
                    "in_u",
                    {"a": "a_coef", "b": "b_coef", "c": "c_coef"},
                    {"in_u": r["in_u"]},
                ),
                Move(
                    "u_roots", {"quadratic": "in_u"}, {"candidate_u": r["candidate_u"]}
                ),
                Move(
                    "positive_only",
                    {"values": "candidate_u"},
                    {"valid_u": r["valid_u"]},
                ),
                Move(
                    "equate_each",
                    {"values": "valid_u", "base": "base"},
                    {"x_roots": r["x_roots"]},
                ),
            ),
            answers=("candidate_u", "valid_u", "x_roots"),
        ),
    )


def model(params: dict) -> ProblemModel:
    """The printed equation as a problem model: k, a, b and c, one ask. The results
    are the ops' own, worked forwards from those four."""
    givens = {name: params[name] for name in ("base", "a_coef", "b_coef", "c_coef")}
    blank = ProblemModel(
        "exponential_equation_lead", givens, _asks(defaultdict(lambda: None))
    )
    return ProblemModel("exponential_equation_lead", givens, _asks(replay(blank, OPS)))


exponential_equation_lead = Problem(
    id="exponential_equation_lead",
    type_id="exponential_equation",
    name="Solve a·k^(2x)+b·k^x+c=0 via u=k^x (non-monic, a fractional u)",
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
        paper="2025 November P1",
        question="1.1.4",
        marks=4,  # candidate u (2) + reject u ≤ 0 (1) + back-substitute (1)
    ),
)
